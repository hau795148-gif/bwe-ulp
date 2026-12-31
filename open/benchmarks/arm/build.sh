#!/bin/bash
set -euo pipefail
kit=$(cd -- "$(dirname -- "$0")" && pwd)
output=${1:?output directory required}
kind=${2:?o3 or san required}
case "$kind" in
  o3) flags=-O3 ;;
  san) flags='-O1 -g -fsanitize=address,undefined -fno-sanitize-recover=all -fno-omit-frame-pointer -no-pie' ;;
  *) exit 2 ;;
esac
mkdir -p -- "$output"
for rate in 16000 48000; do
  gcc -std=c11 -pthread $flags -DOUTPUT_HOP=$((rate/200)) \
    "$kit/src/arm.c" "$kit/src/front_$rate.c" "$kit/src/graph_$rate.c" -o "$output/arm_$rate"
done
