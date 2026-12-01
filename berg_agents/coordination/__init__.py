"""Coordination: how berg's agents reach each other's sessions.

One package for one foundation. Every agent is a peer, every session is
addressable, and the harness's ``Peers`` capability gives the model the tools
while this package supplies the host half it deliberately leaves to the
application - peer identity, routing, and whether a message wakes an idle
recipient. See ``peers`` for that policy.
"""
