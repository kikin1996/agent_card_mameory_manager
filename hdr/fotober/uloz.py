"""Zkopiruje hotovo/ do slozky zakazky: <zakazka>/Fotober/{původní velikost,zmenšená velikost}. Meni jen fotky z fotky.json, kopie s vyznacenim nechava."""
import json,os,shutil,filecmp
B=os.path.expanduser('~/Desktop/2026-Plocha/12/Bendl/');J={'Byt':'Evžena Rošického – byt 2+kk','Stavební pozemek':'Vřesina – stavební pozemek'};n=0
for f in json.load(open('fotky.json')):
    rel=os.path.splitext(f['rel'])[0]+'.jpg'
    for v in('původní velikost','zmenšená velikost'):
        s=f"hotovo/{f['job']}/{v}/{rel}";d=f"{B}{J[f['job']]}/Fotober/{v}/{rel}";assert os.path.isdir(B+J[f['job']])
        os.makedirs(os.path.dirname(d),exist_ok=True);shutil.copyfile(s,d+'.part');os.replace(d+'.part',d);assert filecmp.cmp(s,d,False);n+=1
print('ulozeno',n)
