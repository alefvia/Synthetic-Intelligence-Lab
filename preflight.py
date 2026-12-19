"""Read-only connectivity/config diagnostic, never sends orders or writes cloud."""
import importlib.util, json, os, socket, time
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
            except Exception as e:result['api'][sym]={'status':'failed','error_type':type(e).__name__}
    else:result['api_status']='BLOCKED - DNS ou dependencia ausente'
    return result
if __name__=='__main__': print(json.dumps(report(),indent=2))
