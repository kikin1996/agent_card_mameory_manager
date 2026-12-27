INS=~/Library/Application\ Support/Adobe/Lightroom/Modules/Tours3dHDR.lrplugin
cp "$(dirname "$0")/Tours3dHDR.lrplugin/"{Auto,Nastaveni}.lua "$INS/"; n=$(wc -l < "$INS/log.txt"); echo auto > "$INS/prikaz.txt"
for i in $(seq 1 100); do tail -n +$((n+1)) "$INS/log.txt" | grep -qE 'auto (OK|CHYBA)' && break; perl -e 'select(undef,undef,undef,5)'; done; tail -n +$((n+1)) "$INS/log.txt" | cut -c1-200
