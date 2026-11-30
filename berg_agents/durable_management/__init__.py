"""Durable state: the one home for every store berg keeps.

Conversation records and transcripts, the step store, the outcomes and
guard-progress tables and the turn-persist helper live here, so the
``ui/`` layer owns routes and nothing else. Nothing in this package
executes a turn: the run happens in the process that owns it, and these
modules hold what it leaves behind.
"""
