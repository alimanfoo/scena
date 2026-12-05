---
name: play
description: Performs a Scena prompt.
argument-hint: <prompt file>
---

Read in full the given prompt file and perform its instructions
according to the rules below.

# Performance rules

## Routines

Routines are sequences of instructions. To perform a routine, perform
its instructions in order.

## Named routines

Only perform named routines when called explicitly.

If the prompt contains a routine named "main", call it immediately.
