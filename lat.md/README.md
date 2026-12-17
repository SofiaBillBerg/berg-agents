# Berg Agents Architecture Documentation

An overview of the Berg Agents system architecture, its key design decisions, and its domain concepts: a framework-agnostic core with provider-centric configuration, built on Pydantic AI.

## Overview

A collaborative, human-in-the-loop AI coding assistant in a self-hosted, local-first environment, with persistent, first-class session history.

## Key Architecture Principles

The principles every part of the system is built around.

1. **Framework Agnostic**: Works with any OpenAI-compatible provider without code changes
2. **Human-in-the-Loop Execution**: All major actions require explicit approval for safety
3. **Plugin Extensibility**: Runtime plugin discovery and capabilities
4. **Memory Persistence**: Long-term memory with compaction and keyword recall
5. **Session Consistency**: Unified session model across all entry points

This documentation is part of the lat.md system and provides structured knowledge about the system's architecture and design decisions.
