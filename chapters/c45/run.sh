#!/bin/bash
# usage: run.sh cmd... ; prints "$ cmd" then output
for c in "$@"; do echo "\$ $c"; bash -c "$c" 2>&1; done
