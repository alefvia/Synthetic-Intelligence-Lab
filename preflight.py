"""Read-only connectivity/config diagnostic, never sends orders or writes cloud."""
import argparse, importlib.util, json, os, re, socket, time
from collector import SYMBOLS, STEP, get_history
def report():
    result={'network_dns':False,'websocket_installed':importlib.util.find_spec('websocket') is not None,'cloud_config_complete':all(os.getenv(x) for x in ('CF_ACCOUNT_ID','CF_DATABASE_ID','CF_D1_TOKEN')) and os.getenv('FREE_PLAN_CONFIRMED')=='yes','api':{}}
    try: socket.getaddrinfo('api.derivws.com',443);result['network_dns']=True
    except OSError as e:result['dns_error']=type(e).__name__
    if result['network_dns'] and result['websocket_installed']:
        start=(int(time.time())-90)//STEP*STEP-STEP
        for sym in SYMBOLS:
            try:
                rows=get_history(sym,start);result['api'][sym]={'status':'received' if rows else 'empty','ticks':len(rows)}
            except Exception as e:
                result['api'][sym]={'status':'failed','error_type':type(e).__name__}
                if isinstance(e,RuntimeError) and re.fullmatch(r'Deriv API error: [A-Za-z0-9_]{1,80}',str(e)):
                    result['api'][sym]['api_error']=str(e)
    else:result['api_status']='BLOCKED - DNS ou dependencia ausente'
    result['api_complete']=all(result['api'].get(s,{}).get('status')=='received' for s in SYMBOLS)
    return result
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--require-live',action='store_true')
    options=parser.parse_args()
    result=report()
    print(json.dumps(result,indent=2))
    if options.require_live and not result['api_complete']:
        raise SystemExit(1)
