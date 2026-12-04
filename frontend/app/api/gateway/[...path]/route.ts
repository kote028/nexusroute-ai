import {NextRequest} from 'next/server';
export const dynamic='force-dynamic';
async function proxy(req:NextRequest,{params}:{params:Promise<{path:string[]}>}){
 const {path}=await params;
 if(path.some(p=>!/^[-a-zA-Z0-9_.]+$/.test(p)))return Response.json({detail:'Invalid path'},{status:400});
 const headers=new Headers({'Content-Type':'application/json'});
 const auth=req.headers.get('authorization'); if(auth)headers.set('Authorization',auth);
 const key=req.headers.get('idempotency-key');if(key)headers.set('Idempotency-Key',key);
 try{const res=await fetch(`${process.env.GATEWAY_URL||'http://127.0.0.1:8000'}/${path.join('/')}${req.nextUrl.search}`,{method:req.method,headers,body:req.method==='GET'?undefined:await req.text(),signal:req.signal,cache:'no-store'});
 return new Response(res.body,{status:res.status,headers:{'Content-Type':res.headers.get('content-type')||'application/json','Cache-Control':'no-store','X-Accel-Buffering':'no'}});
 }catch{return Response.json({detail:'Gateway unavailable. Start the backend and check GATEWAY_URL.'},{status:502})}
}
export {proxy as GET,proxy as POST};
