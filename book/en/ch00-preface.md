# Rule Intelligence: A Path Orthogonal to Deep Learning

# Preface　After the Machine Has Heard You

## Why read this book?

The machine did as I asked. I still do not know what it understood. If I have to be there to ask again, perhaps it has only spared me the trouble of moving my hands. Teaching it is different. In my absence it must recognize when to act; when I return, it ought to be able to tell me why it acted. If it cannot tell whether the condition holds, I would rather it stayed still.

This book is for readers who want to understand that difference. A hardware designer might ask what actually has to stay on the device. Someone building a language system might come at it from the other end: what must a machine produce to get from “that sounds like what you meant” to “I can act on that”? *Orthogonal* means asking the question along a different axis, not declaring a winner between rules and deep learning.

**Field check | Motive, as I remember it.** At the Spring Festival in 2007 I was a sophomore studying embedded systems, with no AI coursework. After watching *Chobits*, I seriously wondered whether I could build a girl for myself. Around the same time Spielberg’s *A.I. Artificial Intelligence* sent a chill down my back. The plot has faded; the chill has not. In the library I wondered how a machine might understand, remember, think, even say no to me. I pursued those questions for over a decade, yet once stopped just when things seemed to be going well. I never built “her” and no longer want to. That memory explains why refusal matters to me; it is not evidence that a machine has a will.

## What should remain?

A command has done its job when the action is over. A rule must outlive the occasion: what counts as a trigger, and what it permits, must remain available for inspection. This brings us to a less obvious part of learning. Remembering what someone said is not the same as agreeing to do it from now on. A proposal is worth keeping; adopting it takes grounds of its own.

After reading, try the system in your own words. State the condition, then leave out the part that matters. Does the system stop and ask where it ought to? Ask which rule stayed and where its grounds came from. Change the circumstances and see whether the same boundary holds. **The test is not only what the machine gets right, but what it knows it must not do yet.**

**Field check | The fan illustrates a use, not a lifetime test.** My usual contrast is between saying “turn on the fan” ten thousand times, each time getting an action on demand, and saying once, “When the temperature exceeds 35 degrees, turn on the fan.” The latter teaches a condition the machine can check every day. Exactly 35 is not above 35; a missing reading does not count either. “Remembers for life” means the rule need not expire with the utterance. It is not a storage endurance result or a claim to know the temperature without a reading. Chapter 9 traces the path from voice control to voice programming.

## Where to look for evidence

I distinguish the full research system from the cut-down execution system. The server, dsl_llm, is home to the rule library, learning loop and conversation engine. Putting a trimmed version on an MCU asks how little is needed to execute. Running on the board does not mean the whole system can grow there. For each result, ask which version produced it, what doubt it settles and what remains open.

**Field check | Choose a route by the question.** For things to inspect, turn to the physics problem in Chapter 2, the cost ledger in Chapter 8 and the learning loop in Chapter 9. For the architecture, follow the view of computation in Chapter 3, multiple nodes in Chapter 4, the delegation tree in Chapter 6 and hardware in Chapter 7. My engineering account dates the rule engine to 2017. In August 2026 I spent a full month writing the offline intelligence; that same year a **1MB** MCU firmware image containing the engine ran on real hardware, and in November code solved a physics problem I had worked through on paper. This particular image fitted. It sets no minimum specification for the full server, just as solving that problem guarantees nothing about arbitrary physics problems.

**Field check | What the dates count from.** Dartmouth had already posed AI as a research problem in 1956. I am telling a latecomer’s story, not claiming priority. The idea came in 2007. I wrote three papers in 2007–2009; the first two — *Exploring Artificial Intelligence* (2007) and *Latest Explorations in Artificial Intelligence* (2008) — survive, while the last, *The Origin of Life* (2009), is lost and can be described only from memory. After the papers I stopped for nearly ten years; Chapter 9 takes up why. At the 2026 code reproduction, “eighteen years” counts from the 2008 paper and “nineteen years” from the initial idea. A long journey is not in itself evidence that a route works.
