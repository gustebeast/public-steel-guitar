import json, sys
a=json.load(open(sys.argv[1],encoding='utf-8')); p=sys.argv[2]; b=json.load(open(p,encoding='utf-8'))
b['quality']['manual']=a['quality']['manual']; b['quality']['alternates']=a['quality'].get('alternates',{})
for k in ('order_options','open_items'): b[k]=a[k]
json.dump(b,open(p,'w',encoding='utf-8'),indent=1); print('patched')
