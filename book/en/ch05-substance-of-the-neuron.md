# Chapter 5　The Substance of the Neuron: One Ruler for Different Units

## 5.1 A borrowed name

A name may be borrowed; its properties do not come on loan with it. Set the scale before comparing units. What does each own, what can it change locally, and what can it deliver to its successor? An abstraction may retain only one relationship from its original. That is not a defect. The error is to use its name to reclaim properties deliberately left out.

**Field check | Naming a model.** Rosenblatt’s perceptron in 1958 represented the input–output relation by a weighted sum and activation. “Artificial neuron” has an intelligible history; a multiply-add nevertheless has neither a cell’s energy supply nor its internal regulation. The comparison concerns this operator, not a claim that all artificial networks are stateless.

## 5.2 Four measures

First, resources: does the unit own storage and the means to sustain its activity? Second, computation: can it decide locally how to respond to multiple inputs? Third, direction: can source and destination be distinguished? Fourth, organization: inside the unit, do different parts perform different jobs and constrain each other? The questions need separate answers. Resemblance on one axis must not buy a pass on the others.

**Field check | Cell and operator, a qualitative comparison.** A neuron sustains its activity, can receive thousands of synaptic inputs and transmits along particular connections. Nucleus, mitochondria and ion channels do different work. Weights and activation retain a local input transformation without reproducing this organization inside an operator. The original calls this “three and a half out of four” non-correspondences. The half is the author’s qualitative judgment, not a statistic.

**Field check | The limits of the speed paradox.** The original sets firing rates of hundreds of Hz beside chip clocks of billions of Hz, an inexpensive MCU costing a few jiao and roughly 86 billion neurons. The contrast of more than a million to one motivates a question about organization. A spike is not a clock cycle, nor is a cycle a unit of useful work. Dividing the figures measures neither intelligence nor efficiency. Literature checks remain outstanding on the scope of the frequency figures and on the cortical layers and columns discussed below.

## 5.3 Keep the scale fixed

Changing the object is no reason to change the criteria. If resources are logically isolated rather than physically independent, say so. If the auditable part is a return path rather than a complete causal history, grant only that. A correspondence so qualified can tell a designer what must be preserved. For precisely the same reason it is not proof of identity.

**Field check | A rule node.** The node shares no writable state with its neighbours, owns local rules and a matcher, sends delegated requests and receives attributable returns, and has distinct input, matching and execution roles. The author finds a structural correspondence on all four axes. Local state on a shared host is not metabolic independence; an auditable return is not a synapse. The diagram compares organization, not ancestry.

![Three kinds of unit compared](../figures/fig5_神经元三方对照.svg)

## 5.4 A common structure need not mean a common skill

The same arrangement of units can hold different contents. Specialization may arise from differences in inputs, connections and local learning without requiring another kind of basic machine. Local revision also offers a test: before changing anything, identify what should change and what must not. Without such a test, locality is merely the editor’s intention.

**Field check | Learning and forgetting.** The original draws inspiration from six cortical layers and columnar organization, the specialization of vision and language, and the observation that learning to ride need not erase an old skill. Not every cortical region fits a uniform template; the literature check remains open. Shared-weight updates can interfere with old capabilities. Adaptation methods such as LoRA restrict trained parameters but do not guarantee retention. On the rule side, Formula 5 proposes an insertion at the failing node; positive and negative replays and a named review precede activation. That is an auditable change boundary, not a physiological result.

## 5.5 Keep the mismatch visible

Activity in the absence of an external request is a separate criterion. The distinction between scheduled work and self-initiated work is who initiates it. A faster clock or a more frequent background job does not transfer that authority. I would rather leave this square in the comparison empty than fill it with a pleasing term that cannot be tested.

**Field check | Resting activity and background jobs.** Resting potentials, spontaneous oscillation and dreaming prompted the author to ask what happens when nobody asks a question. These rule nodes depend on input or scheduling; shadow mining and the edge observation loop have engineered triggers. Running while the user is silent establishes neither endogenous activity nor consciousness.

## 5.6 Content can describe content, not abolish boundaries

Separating a representation from its interpreter lets a system describe some of its own operations in its own notation. The word “some” matters. Changing content is not changing the host that interprets it. Consistency under stated rules is not a complete proof of oneself. Inspection may take one step further inward without granting the inspector unlimited power.

**Field check | Representation, interpretation and review.** Recalling the lost 2009 essay *The Origin of Life*, the author relates Lisp’s code–data homoiconicity to an analogy: DNA, ribosome, enzyme and checkpoint alongside rule text, interpreter, primitive and review gate. These are comparable roles, not a model of cellular mechanisms. The **110KB pattern file** burned into an MCU exemplifies deployable content; it is not the size of the complete image. Gödel’s incompleteness results and the halting problem counsel precision about self-reference and decision: reviewing one rule does not decide termination for every program.

---

第五章完。
End of Chapter 5.
