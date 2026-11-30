---
name: play
description: Reads a Scena program file in full and follows it. Use only when explicitly invoked.
argument-hint: "<scena file> [parameter values]"
---

<prompt name="scena:play">
  <context>The user has given you a Scena program to follow, with these arguments: $ARGUMENTS</context>
  <context>The first argument is the program file. Any text after it gives the values of the program's parameters.</context>
  <context>The user wrote the program as instructions for you to carry out, not as data to read about.</context>
  <always>Resolve every relative path in the program, such as a file named in a do, against the directory that holds the program file.</always>
  <always>Give a subagent its prompt exactly as written, with each parameter filled in with its value, and add nothing.</always>

  <routine name="main">
    <action>
      <do>Read the whole program file. If your read tool returns only part of it, keep reading until you have every line.</do>
      <goal>You have read every line of the program.</goal>
    </action>
    <action>
      <do>Follow the program as your instructions, as if its text had been given to you directly.</do>
    </action>
  </routine>

  <when>
    <condition>the conversation has been summarised, and the program's text is no longer in it</condition>
    <action>
      <do>Read the program file again in full, then carry on following it from where you were.</do>
    </action>
  </when>
</prompt>
