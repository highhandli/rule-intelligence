# Chapter 1　The Starting Point: Reading a Compressed Blueprint

## What is on the drawing, and what is not

To understand a rule machine, start not with its answer but with what survives a change of wording. The words can fall away. What remains is where to get a value, how to process it and where to send the result. Write those relations down and there is some knowledge worth passing on. Whether the machine has learned it is a question for the next utterance.

A drawing deserves the same care. A working machine may reveal the significance of an early sentence. It cannot add a sentence to what its author wrote. By the end of this chapter you should be able to take apart a composed rule, locate the binding and trace the return. You should also be able to distinguish instructions for learning from a tested result of learning.

**Field check | How far the manuscripts go.** I enrolled in 2005. Between the spring terms of my sophomore and junior years, in 2007–2008, I wrote *Exploring Artificial Intelligence* and *Further Explorations in Artificial Intelligence* in the library. There was no faculty assignment, laboratory or peer review. In my account Hinton’s wave was just gathering and GPT was fourteen years away; that is how I look back on the period, not a basis for dating the technology. The surviving texts are `E:\dsl_llm\人工智能探索.txt` and `E:\dsl_llm\人工智能最新探索.txt`. On its fifth layer, detailed matching, the latter says that a folder or file name identifies the category and its contents hold the layer’s data. Compare that 2008 description with `agriculture/rules/agriculture.pt` and `rules/pure-v1.pt`: directories classify; files hold rules. The paper does not spell out the entire present architecture. The links I later drew between distributed search across nodes and GPUs, the cerebral cortex, expert systems and a chip sketch are interpretations, not a proof of equivalence in the manuscript. The third paper, *The Origin of Life* (2009), is lost; its contents survive only in memory.

## From an utterance to a reusable rule

Begin with the part of an utterance that varies. A pattern specifies what shape counts as a match; a slot gives the matched data a name. The script can use that name without knowing which wording the speaker chose. Different phrasings can thus lead to the same computation. Similar-looking ones need not be entitled to run the same script.

Now look beyond the text. A child rule can return more than “matched”: it can bring back a result. Its parent waits and uses that result in a further computation. Alternatively the rules can be branches rather than links in a chain; follow the one that matches. What matters is not the height of the tree but that the product of composition is still a rule. Another rule can use it. That is closure here. The structure can grow in depth; no individual call is thereby entitled to run forever.

**Field check | A card for the five formulas.** The labels “Formula 1” through “Formula 5”, and the terms *placeholder* and *slot*, belong to the November 2026 restatement. The five were set out explicitly on **November 23, 2026**, eighteen years after the 2008 paper. The card is not a page from that paper.

| Formula | Notation | What to inspect |
|---|---|---|
| 1 | `A = placeholderA + slotA` | Join text into a pattern; bind a value for the script. |
| 2 | `B = (placeholderA \| placeholderB) + slotA` | Change the wording but keep the slot and script. |
| 3 | `C = A + B` | Compose child rules in sequence; return results for the parent to process. |
| 4 | `C = A \| B` | Choose a branch and run the matching branch’s script. |
| 5 | Learning formula | Generate rules and scripts; selection must follow generation. |

**Field check | Reading the signs.** Put `C` back in the position of `A` or `B` and composition can proceed again. `|` means “or”. For `+`, look at the layer: Formulas 1 and 2 join text, Formula 3 connects child rules, and only in a script such as `add v1 v2` are numbers being added. Read Formula 3 as arithmetic and you lose track of who owes whom a result.

![Field check: minimal grammar of the five formulas](../figures/fig1_五公式.svg)

## Working back from what survived

Much of understanding a machine is keeping close neighbours apart. Notation in a file is available for inspection. Running it is another matter: what capabilities did the host provide? A manual telling a machine how it ought to learn is different again from a record that it did learn. With those distinctions, old material can do useful work. It needs neither embellishment nor a glass case.

**Field check | Inspectable code fossils.** The laptop I used in hospital to write the book is the machine on which I wrote Pattern in 2017. The source chapter points to `E:\pattern\` and identifies the following traces. These are reported artifacts, not fresh test runs for this chapter.

- In `add.pt`, `\|${v1}\|${v2}\|` matches `|1|20|`; the script performs `add v1 v2`. I registered `add` myself in C, my first primitive. Behind it lay variable binding, expression evaluation and primitive dispatch, not blanket permission for rule files to compute anything they please.
- `sub.pt` uses `$%{exp2}` to reference a named expression; `expsize` can measure its length. This reference predates the explicit statement of Formula 3 by nine years. `file.pt` begins with `#!pattern.exe`; its `xml1` and `xml2` recurse into each other to parse nested XML. The outer rule can use a rule again, consistent with the closure reading.
- `readme.txt` proposes looking up the answer 2 to “what is 1 plus 1?”, then storing expression and answer so the next query can be answered. It records the intention behind Formula 5, not a learning review process in production in 2017.
- I wrote in the readme that I chose *pattern* thinking it meant the act of matching; only later did I learn the word *match*. A `match.exe` survives in the directory. Avoiding a name associated with the dating site `match.com` is my recollection of the decision. The name that stuck is apt: matching is an act; the pattern is what can be stored, composed, learned and compressed.

## Where repetition takes place

Both approaches repeat simple operations. Deep learning repeats multiply-adds and adjusts representations in a continuous space. It can relate an unfamiliar input to a familiar one, but a plausible answer generally does not arrive with a stepwise semantic account of its origins. The rule route composes matches and scripts, passing results among discrete, named primitives. To revisit an answer, follow its rule back to the bound values and execution path. The price is registration of primitives. Where the rules run out, conviction in the voice is no substitute.

Neither route creates from nothing. The distinction matters when something goes wrong: do I need a likely interpretation, or grounds sufficient to authorize an action? A machine may need both without giving them equal authority.

**Field check | A boundary encountered in practice.** My engineering account records an unsuccessful attempt in August 2026 to do speech recognition with the rule engine on an ESP32-P4. Instead, a phone app transcribed offline with sherpa-onnx, and the text went over HTTPS to the board. Rules interpreted it on the path to Modbus equipment control. Text matching did not do acoustic recognition in this implementation; that is not a verdict on perception research. It gives concrete meaning to the division in Chapter 6: statistics proposes, rules govern execution.

## The bottleneck is not matching speed

Running old rules faster does not supply the missing rule nobody wrote. That is the difficulty of knowledge acquisition: proposals need a source, yet what survives must be more reliable than a proposal. If only the person who wrote the engine can teach it, an expanding library merely brings the remaining gaps into sharper focus.

**Field check | Engineering chronology, in the author’s account.** After I wrote Pattern in July 2017 the engine and manuscripts lay dormant for about nine years, 2017–2026. A hardware engineer working alone could not fill the library. Generators were becoming widely available in 2022; I did not then see a source of candidates in them. A work review in August 2026 finally moved me. The project was not my responsibility, but “not a bit of innovation” stung. Remembering a rule engine reportedly used for translation, I declined Copilot’s suggestion to start on Windows/Linux and went straight to an MCU. The month of work in Chapter 8 was done at home after hours. The **1MB** image held `https_server`, Modbus, Wi-Fi, Bluetooth and the rule engine. The five formulas were set down on November 23; on the 24th my engineering record reports the loop complete in dsl_llm; on the 25th–26th I pursued the architecture, chip, neural node and delegation tree ideas. This gives an order of work, not proof of priority or a fabricated chip.

**Field check | The problem’s ancestry.** The introduction to *Exploring Artificial Intelligence* looks back to Dartmouth in 1956. John McCarthy, Marvin Minsky, Nathaniel Rochester and Claude Shannon initiated the meeting; McCarthy proposed the name for the field. Expert systems flourished in the 1970s–80s and encountered a knowledge-acquisition bottleneck as they grew. From the 1980s to the 2010s connectionism revived and deep learning rose. My 2007–2008 papers were not a symbolic AI supervisor’s assignment, but the question was hardly unasked. There is also a compiler lineage: Chomsky’s work on formal grammars in 1956–59 influenced both compiler front ends and early natural language understanding. Syntax analysis had a layer to itself in the second paper’s eight-layer design. Around 2013–2015 I struggled through *Compilers: Principles, Techniques, and Tools*, the Dragon Book. By my recollection, a year or two later Pattern made placeholders, slots and scripts into an executable grammar in 2017. That reading can account for an influence on the engine, not on papers I had already written.

## What learning keeps and execution trusts

The name dsl_llm brings executable grammar and statistical proposals together, but their jobs are not symmetric. Uncovered phrasings can yield candidates; shadow matching can accumulate samples. The centre keeps the material, replays inputs that ought to match and ones that ought not to, and packages accepted rules after review. The edge executes delivered rules, not a guess that has just surfaced. Learning tries to change rules. Execution needs them to stay still long enough to explain what just happened.

Growing from a DSL into territory occupied by an LLM does not mean turning scripts into weights. It means that something for which we could only offer a proposal yesterday has a checkable procedure today. Remove the proposer: can the learned part still run on rules? Give it an input that should not match: does the boundary still hold? If not, the territory has not grown. Covering most semantics with rules is the direction of this book, not a result delivered by this chapter.
