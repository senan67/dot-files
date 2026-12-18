#!/usr/bin/env bash

for zone in /sys/class/thermal/thermal_zone*; do
  [ -r "$zone/type" ] || continue
  [ -r "$zone/temp" ] || continue

  if [ "$(cat "$zone/type")" = "x86_pkg_temp" ]; then
    value=$(cat "$zone/temp")
    printf '%d°C\n' "$((value / 1000))"
    exit 0
  fi
done

printf 'N/A\n'
