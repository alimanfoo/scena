---
template: home.html
hide:
  - navigation
  - toc
---

# Scena

<section class="scena-intro" markdown="1">

A scripting language for agents.

</section>

<figure class="scena-script" markdown="1">

<figcaption>cheese-shop.scena.xml</figcaption>

```xml
--8<-- "cheese-shop.scena.xml"
```

</figure>

<figure class="scena-trace" markdown="1">

```text
> /scena:play cheese-shop.scena.xml
Welcome to the cheese shop! Which cheese would you like today?

> Wensleydale?
Ah, Wensleydale, a fine choice. I'm afraid the last wheel went out this morning, and the new delivery is stuck behind a flock of sheep on the Dales road. Is there another cheese I can help you with?

> Stilton?
I'm so sorry, but the Stilton is out too. It's resting in the cellar, and a cheese that good mustn't be hurried. It isn't ready for the shop floor yet. Is there another cheese you had in mind?

> Good afternoon.
Good afternoon, and thank you for visiting the cheese shop. Do come again.
```

<figcaption>One visit, in Claude Code.</figcaption>

</figure>
