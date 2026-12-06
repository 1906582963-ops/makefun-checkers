from http.client import HTTPConnection
import json,os,sys

STEP={}
JUMP={}
VALUE={}
SQUARE={}
BUDGET=20000
for i in range(32):
 y=i//4
 x=2*(i%4)+y%2
 SQUARE[chr(97+x)+str(y+1)]=i
 for p in (1,2,-1,-2):
  rank=y if p>0 else 7-y
  center=min(x,7-x)+min(y,7-y)
  VALUE[p,i]=130+3*center if abs(p)==2 else 100+3*rank+2*center+5*(rank==0)
  steps=[]
  jumps=[]
  for dy in (1,-1):
   if abs(p)==1 and dy*p<0:
    continue
   for dx in (1,-1):
    if 0<=x+dx<8 and 0<=y+dy<8:
     j=(y+dy)*4+(x+dx)//2
     steps.append((j,1<<j))
     if 0<=x+2*dx<8 and 0<=y+2*dy<8:
      k=(y+2*dy)*4+(x+2*dx)//2
      jumps.append((j,1<<j,k,1<<k))
  STEP[p,i]=steps
  JUMP[p,i]=jumps

def crown(p,j):
 return 2 if p==1 and j>=28 else -2 if p==-1 and j<4 else p

def jump(b,p,i,j,us,opp,cap,gain,moves):
 q=crown(p,j)
 if q==p:
  occ=us|opp
  more=False
  for m,hit,k,land in JUMP[p,j]:
   if opp&hit and not occ&land:
    jump(b,p,i,k,us,opp^hit,cap|hit,gain+VALUE[b[m],m],moves)
    more=True
  if more:
   return
 moves.append((gain+VALUE[q,j]-VALUE[p,i],i,j,cap,q))

def generate(b,us,opp,depth):
 occ=us|opp
 bits=us
 takes=[]
 steps=[]
 while bits:
  bit=bits&-bits
  bits^=bit
  i=bit.bit_length()-1
  p=b[i]
  for m,hit,j,land in JUMP[p,i]:
   if opp&hit and not occ&land:
    jump(b,p,i,j,us^bit,opp^hit,hit,VALUE[b[m],m],takes)
  if not takes and (depth or not steps):
   for j,land in STEP[p,i]:
    if not occ&land:
     q=crown(p,j)
     steps.append((VALUE[q,j]-VALUE[p,i],i,j,0,q))
     if not depth:
      break
 return takes or steps

class Limit(Exception):
 pass

def search(b,us,opp,value,quiet,left,depth,a,z):
 global nodes
 nodes-=1
 if nodes<0:
  raise Limit
 if quiet>=40:
  return 0
 moves=generate(b,us,opp,depth and left)
 if not moves:
  return -9000-left
 if not left:
  return 0
 if not depth and not moves[0][3]:
  return value*(70-quiet)//70
 best=-9999
 moves.sort(reverse=True)
 for move in moves:
  score=child(b,us,opp,value,quiet,left,depth,a,z,move)
  best=max(best,score)
  if best>=z:
   return best
  a=max(a,best)
 return best

def child(b,us,opp,value,quiet,left,depth,a,z,move):
 gain,i,j,cap,p=move
 b=b.copy()
 b[i]=0
 b[j]=p
 bits=cap
 while bits:
  bit=bits&-bits
  bits^=bit
  b[bit.bit_length()-1]=0
 return -search(b,opp^cap,us^(1<<i)^(1<<j),-value-gain,
  0 if cap else quiet+1,left-1,max(0,depth-1),-z,-a)

def choose(state):
 global nodes
 legal=state["legal_moves"]
 if len(legal)==1:
  return legal[0]
 pieces,side,quiet=state["position"].split()
 sign=1 if side=="b" else -1
 b=["Ww.bB".index(p)-2 for p in pieces]
 quiet=int(quiet)
 us=opp=value=0
 for i,p in enumerate(b):
  if p*sign>0:
   us|=1<<i
   value+=VALUE[p,i]
  elif p:
   opp|=1<<i
   value-=VALUE[p,i]
 roots=[]
 for move in legal:
  path=[SQUARE[move[k:k+2]] for k in range(0,len(move),2)]
  i,j=path[0],path[-1]
  q=crown(b[i],j)
  gain=VALUE[q,j]-VALUE[b[i],i]
  cap=0
  for x,y in zip(path,path[1:]):
   if abs(x-y)>5:
    m=(x+y)//2+x//4%2
    gain+=VALUE[b[m],m]
    cap|=1<<m
  roots.append(((gain,i,j,cap,q),move))
 roots.sort(reverse=True)
 nodes=BUDGET
 left=state["max_plies"]-state["plies"]
 try:
  for depth in range(1,left+1):
   score=-9999
   for k,(move,_) in enumerate(roots):
    s=child(b,us,opp,value,quiet,left,depth,score,9999,move)
    if s>score:
     score,index=s,k
   roots.insert(0,roots.pop(index))
   if abs(score)>=9000:
    break
 except Limit:
  pass
 return roots[0][1]

def post(c,path,data,retry=False):
 c.request("POST",path,json.dumps(data),{"Content-Type":"application/json"})
 with c.getresponse() as r:
  raw=r.read()
  if r.status==200:
   return json.loads(raw)
  print(raw.decode(),file=sys.stderr,end="")
  if r.status!=400 or not retry:
   raise SystemExit(r.status)

def main():
 c=HTTPConnection(os.environ["MAKEFUN_ENV_URL"].split("/")[2])
 while (g:=post(c,"/game",{}))["status"]!="done":
  while g["status"]=="your_move":
   data={"game":g["game"],"move":choose(g)}
   first=g["legal_moves"][0]
   g=post(c,"/move",data,True)
   if g is None:
    data["move"]=first
    g=post(c,"/move",data)

if __name__=="__main__":
 main()
