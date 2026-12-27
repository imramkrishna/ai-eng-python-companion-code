#!/bin/bash
# usage: session.sh cmdfile  -- runs each line in ONE shell, echoing "$ line"
while IFS= read -r line; do
  echo "\$ $line"
  eval "$line" 2>&1
done < "$1"
