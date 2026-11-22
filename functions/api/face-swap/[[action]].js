import {runFaceSwap} from '../../../provider/face-swap-service.mjs';

export async function onRequest({request,env}) {
  const u=new URL(request.url);
  if(!u.pathname.startsWith('/api/face-swap/'))return new Response('Not found',{status:404});
  const action=u.pathname.slice('/api/face-swap/'.length);
  if(!['config','quote','confirm','status','result'].includes(action))return new Response('Not found',{status:404});
  return runFaceSwap(request,env,action);
}
