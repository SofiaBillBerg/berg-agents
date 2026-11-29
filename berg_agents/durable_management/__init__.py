"""Durable state: the one home for every store berg keeps.

Conversation records and transcripts, the step/steer store, and the
turn-persist helper live here so the ``ui/`` layer owns routes and
nothing else. The pgtask execution layer (:mod:`berg_agents.durable_layer`)
stays separate: it runs turns, it does not hold their state.
"""
