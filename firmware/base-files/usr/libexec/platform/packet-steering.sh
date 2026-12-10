#!/bin/sh

/usr/libexec/network/packet-steering.uc "$@"

for queue in /sys/class/net/eth[0-9]*/queues/rx-*/rps_cpus; do
	[ -e "$queue" ] && echo 0 > "$queue"
done
