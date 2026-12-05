import {NextRequest} from 'next/server';
export const dynamic='force-dynamic';
async function proxy(req:NextRequest,{params}:{params:Promise<{path:string[]}>}){
 const {path}=await params;
 if(path.some(p=>!/^[-a-zA-Z0-9_.]+$/.test(p)))return Response.json({detail:'Invalid path'},{status:400});
 const headers=new Headers({'Content-Type':'application/json'});
 const auth=req.headers.get('authorization'); if(auth)headers.set('Authorization',auth);
 const key=req.headers.get('idempotency-key');if(key)headers.set('Idempotency-Key',key);
 let body: Uint8Array | undefined;
 if(req.method!=='GET' && req.body){
  const reader=req.body.getReader(); const chunks: Uint8Array[]=[]; let size=0;
  try { while(true){const {done,value}=await reader.read();if(done)break;size+=value.byteLength;
   if(size>65536){await reader.cancel();return Response.json({detail:'Request body exceeds 65536 bytes'},{status:413});}chunks.push(value);}
  }finally{reader.releaseLock();}
  body=new Uint8Array(size);let offset=0;for(const chunk of chunks){body.set(chunk,offset);offset+=chunk.byteLength;}
 }
 try{const res=await fetch(`${process.env.GATEWAY_URL||'http://127.0.0.1:8000'}/${path.join('/')}${req.nextUrl.search}`,{method:req.method,headers,body:body as BodyInit | undefined,signal:req.signal,cache:'no-store'});
 return new Response(res.body,{status:res.status,headers:{'Content-Type':res.headers.get('content-type')||'application/json','Cache-Control':'no-store','X-Accel-Buffering':'no'}});
 }catch{return Response.json({detail:'Gateway unavailable. Start the backend and check GATEWAY_URL.'},{status:502})}
}
export {proxy as GET,proxy as POST,proxy as DELETE};
