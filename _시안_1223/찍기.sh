# 시안.html 을 창 없이 그림 세 장으로 (Edge 헤드리스)
cd "$(dirname "$0")"; D="$(cygpath -m "$PWD")"
for p in off:4_켜기전 live:1_방송중 bad:2_채팅끊김 set:3_설정; do
 "/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe" --headless=new --disable-gpu --allow-file-access-from-files --user-data-dir="E:/VFactory/temp/claude/s/564896314233/scratchpad/edge_${p%%:*}" --hide-scrollbars --force-device-scale-factor=1.5 --window-size=1440,820 --screenshot="$D/${p##*:}.png" "file:///$D/시안.html#${p%%:*}" >/dev/null 2>&1 &
done; wait
