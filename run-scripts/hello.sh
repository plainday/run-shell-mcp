#!/bin/bash

set -u

echo "hostname: $(hostname)"
echo "server_time: $(date '+%Y-%m-%d %H:%M:%S %Z')"

if [ "$#" -eq 0 ]; then
  echo "args: none"
fi

if [ "${1-}" != "" ]; then echo "arg1: $1"; fi
if [ "${2-}" != "" ]; then echo "arg2: $2"; fi
if [ "${3-}" != "" ]; then echo "arg3: $3"; fi
if [ "${4-}" != "" ]; then echo "arg4: $4"; fi
if [ "${5-}" != "" ]; then echo "arg5: $5"; fi
if [ "${6-}" != "" ]; then echo "arg6: $6"; fi
if [ "${7-}" != "" ]; then echo "arg7: $7"; fi
if [ "${8-}" != "" ]; then echo "arg8: $8"; fi
if [ "${9-}" != "" ]; then echo "arg9: $9"; fi
