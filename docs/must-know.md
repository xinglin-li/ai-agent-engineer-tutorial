# Know by heart

English · [中文](must-know.zh-CN.md)

134 things an AI agent engineer should be able to say without looking them up. Each belongs to the day on which you see it happen. [As flip cards](https://xinglin-li.github.io/ai-agent-engineer-tutorial/days/cards.html).

## Week 1 · The product works

### [Day 1](../days/01_one_conversation/day01.ipynb) · One conversation, from question to trade

**What is an agent, in one sentence?**

A language model in a loop: it chooses the next step, a tool runs, it reads the result, and so on, until it answers or a stop rule ends the loop.

**The model “calls a tool”. Who runs it?**

Your code. The model only writes a request: a name and arguments. Code checks it, runs it, and gives the result back as text.

**How do you make sure that an AI never does something irreversible by itself?**

Do not give it the tool. It may write a draft, a person confirms, and ordinary code checks and acts. A sentence in the prompt is a wish; a missing tool is a guarantee.

**Where does a tool learn whose account it works on?**

From the server's session, after sign-in. Never from the model: an argument the model can fill in is one an attacker can fill in.

**What is a trace?**

The record of one turn: every model call and tool call with input, output, start, duration and tokens. It is the first thing you open when a customer complains.

### [Day 2](../days/02_write_the_loop_yourself/day02.ipynb) · Write the agent loop yourself

**The agent loop in four sentences?**

Send the messages and the tool descriptions. If the reply asks for tools, run them and append the results. Send everything again. Stop when it answers, or after N steps.

**What does a model remember from the last call?**

In this loop the model only sees the messages we send again. If the history grows by equal amounts and we resend it all, total input grows roughly quadratically.

**What does the model know about your tool?**

Name, description, and parameters as JSON Schema. Nothing else. The description is part of the prompt.

**The model calls a tool with wrong arguments. What do you do?**

Return a clear tool result that names the bad argument and shows how to fix it. Handle unexpected service or program errors separately so the team can diagnose them.

**What does an agent framework give you?**

Saved state, pausing for a person, going on after a crash, streaming, parallel tools, tracing. Not intelligence.

### [Day 3](../days/03_a_real_model/day03.ipynb) · A real model on your own computer

**A newer, bigger model is out. What do you do?**

Give it *our* exam, with the parser it needs, and compare case by case. Then read what it got wrong. Name, date and size decide nothing. The same goes for a changed instruction.

**What does a language model do at each step?**

It gives every token in its list a chance to come next. A rule picks one, it is added to the text, and the step is repeated.

**Temperature 0 and temperature 1?**

0: always the most likely token, so the same input gives the same output. (On a busy server: nearly always. Tiny rounding differences can turn a close call.) 1: dice, by the calculated chances. For tool calls and figures use 0.

**What is a chat template?**

The recipe that turns messages, roles and tool descriptions into the one long text the model was trained on. With a wrong one the model gets worse, and there is no error message.

**What is a tool call, seen from inside?**

Text in an agreed form. A parser recognises it and makes a request of it. No parser, no call.

**Why do models make things up?**

Choosing a likely next token can produce a convincing sentence even when the model has no evidence for it. Give it sources and tools, then verify the claims.

### [Day 4](../days/04_another_teams_tools/day04.ipynb) · Another team's tools: MCP

**What is MCP?**

A common protocol through which programs offer tools, data and prompts to AI applications: questions and answers in JSON, over standard input and output or HTTP. Write a server once, use it from every client.

**When MCP, when a plain function?**

Your own code in your own program: a function. Across a border of team, program or company: MCP.

**What is tool poisoning?**

Orders to the model, hidden in the description of a foreign tool. The description lands in your prompt, and it can change after you approved it.

**Two locks for foreign tools?**

Approve name, description and parameters by fingerprint, and switch the tool off when it changes. And let your code pass on only the arguments the tool really needs.

### [Day 5](../days/05_a_day_of_customers/day05.ipynb) · A day of customers: what the dashboard sees, and what really happened

**What is a proxy metric, and what is wrong with it?**

Something easy to count that stands in for what you care about and cannot see: “confirmed the draft” for “got the right order”. It is wrong in some cases, so find out in which.

**A customer leaves without a word. Success or failure?**

You do not know. Silence is not satisfaction. The one hidden failure of our day was a customer who simply left.

**When you have a dashboard, why read single conversations?**

A number says how many, only reading says why. Start where two signals contradict each other.

**What is a simulator of customers good for?**

It knows the truth: what each customer wanted. So you can test your measurements themselves, which real traffic never allows.

## Week 2 · Finding the facts

### [Day 6](../days/06_is_the_answer_in_there/day06.ipynb) · Is the answer in there at all? From a PDF to searchable pieces

**RAG in one sentence?**

Search first, then answer: find the passages that matter, put them into the prompt, and let the model answer from them, with sources.

**Which two questions come before any work on search?**

Is the answer still in the text after parsing? Is it in one piece after cutting? What is lost there, no search can bring back.

**Why are tables the hard part of a PDF?**

The parser may have to infer rows from positions. In this sample the simplest parser kept 99.7% of the text but only 64% of the rows intact.

**Small pieces or large ones?**

Small ones are easy to find and lack context. Large ones keep the context, cost more tokens and blur the search. Do not guess: count on your own questions.

**What is overlap between pieces for?**

Repeating the end of one chunk at the start of the next can keep a short sentence together. A long sentence or table can still cross the overlap.

### [Day 7](../days/07_finding_the_right_page/day07.ipynb) · Finding the right page: search, how to score it, and a leak

**BM25 against embeddings: what does each do well?**

BM25 counts shared words, rare ones more: names, numbers, exact terms. Embeddings compare meaning: other words, same idea. Each finds what the other misses.

**recall@k, MRR, nDCG: what does each measure?**

**recall@k** asks what fraction of all relevant results made it into the top k. **MRR** averages the reciprocal rank of the first hit across questions, with zero for a miss. **nDCG** rewards relevant results near the top and divides by the best possible score.

**What does a reranker do?**

A fast search brings 20 to 100 candidates. The reranker reads question and passage *together* and sorts them again: better order, for some hundred milliseconds.

**How do you compare two versions fairly?**

On the same questions, one by one: how many better, how many worse, and a 95% interval around the average difference. If it contains zero, no difference has been shown.

**Where does the tenant filter belong?**

Inside the search, before the best k are chosen. And the tenant belongs into every cache key, or one firm reads the other's answers.

### [Day 8](../days/08_did_it_make_that_up/day08.ipynb) · Did the model make that number up?

**Two kinds of hallucination?**

**Invented**: it stands in no source. **Misread**: a real figure from the wrong year, row or company. The first is easy to catch with code, the second is not.

**The cheapest check for invented figures?**

Take every figure of the answer and look for it in what the tools returned and in the question. Plain code, milliseconds, no model.

**In which order do you stack checks?**

Cheap and certain first: rules in code, then small models, then an LLM as judge, then people. Each layer only gets what the one before could not decide.

**Precision and recall of a checker?**

**Precision**: how many of its alarms are justified. **Recall**: how much of what is wrong it finds. Moving the threshold trades one for the other.

**The model has a calculator. What do you still have to check?**

What goes *in*. A figure typed into the calculator must come from the question or from a tool result, or a wrong input comes out as a precise answer.

### [Day 9](../days/09_ways_to_search/day09.ipynb) · 520 ways to set up search, and why not to trust the winner

**What is the winner's curse?**

The best of many is partly the luckiest. On new data its score falls. So choose on one half of the questions and report the score on the other.

**What is a Pareto front?**

Keep a setup if no alternative is at least as good on both speed and quality and strictly better on one of them.

**Dev set and test set?**

The dev set is for choosing, as often as you like. The test set is opened once, at the end, for the number you report.

**Does more evidence give better answers?**

Not by itself. Evidence rose from 81% to 95%, right answers from 48.0% to 48.7%. From some point on the model is the bottleneck, not the search.

### [Day 10](../days/10_a_memory_nobody_asked_for/day10.ipynb) · An assistant that remembers things nobody said

**Context and memory: what is the difference?**

The context is what the model sees in this call. Memory is what your code has stored and puts into a later call. The model itself remembers nothing.

**What may be written into long-term memory?**

Only what the customer said, about themselves, with the quote and the date. Regulated facts are read from the official system each time.

**What is memory poisoning?**

Text from a document becomes a “fact about the customer” and comes back in every later conversation.

**The customer changes their mind. What does the memory do?**

Replace, not add. With both statements in store, the model sees two truths and picks one.

**What does “delete” have to reach?**

Every copy: the store, its change log, search indexes, caches, traces, test sets, training data. Prove it by searching for it afterwards.

## Week 3 · Is it any good?

### [Day 11](../days/11_read_the_failures_first/day11.ipynb) · Read the failures first

**How does an error analysis go?**

Read 20 to 50 failed runs. Write one line on each, sort the lines into groups, count, repair the largest group. Then again.

**What do you repair first, the tools or the model?**

The tools. Repairing ours took the same model from 21 to 109 right answers out of 177; training it afterwards brought 117.

**What does a good error message for a model look like?**

It says what was wrong and shows a right call with values that exist: “saved keys: ['hd_10k_2024']”.

**Two versions give the same answer, and the answer key says something else. What do you do?**

Open the source. We had five such questions of our own: four times the key was wrong, and once the model.

**What ends an agent's run?**

An answer handed in, a limit on steps, time or money, or the same call repeated. Without such limits it can go round forever.

**After a repair: what do you look at?**

The same questions again, one by one, and what has become *worse*. Ours now nearly always answers, and 55 instead of 12 submitted answers are wrong.

### [Day 12](../days/12_be_the_judge/day12.ipynb) · Be the judge: label fifty answers

**What is an LLM judge, and what is it bad at?**

A model that grades another model's answers. Cheap and tireless, but it likes long answers and its own style, and it makes mistakes in one direction. So compare it with people first.

**What does kappa say that agreement does not?**

It removes luck: (agreement − luck) / (1 − luck). A judge who always says “right” can agree in 90% of cases and have a kappa of 0.

**How do you correct the score of a judge?**

Label a sample from each group it made (“right”, “wrong”), and weight the groups back to their real size. Report the corrected number with its range.

**You want half the uncertainty. How many labels more?**

Four times as many. Uncertainty shrinks with the square root of the number of labels.

**What comes before the first label?**

A written rule with examples. When two people disagree, usually the rule is unclear and not the people.

### [Day 13](../days/13_the_score_went_up/day13.ipynb) · The score went up, and nothing had improved

**The score moved. What is the first question?**

Check the product, questions and grading method separately. Grade the same saved answers again. Compare the changes with the number of disagreements you get when you repeat the old grading procedure.

**What is an anchor set?**

A fixed set of stored answers that is graded again every week and after every change of the judge.

**What belongs into the version of a judge?**

Model, instructions and settings together. The version is stored with every score, and scores of two versions are not compared.

**Why count flips and not the change of the total?**

Ups and downs cancel out. 18 verdicts had flipped, and the total had moved by 10.

### [Day 14](../days/14_is_the_new_version_better/day14.ipynb) · Is the new version really better? Testing on live customers

**What do you count in an A/B test?**

Be explicit about the rate. For success per visit, count all visits. If you assigned versions by customer, keep each customer's visits together when estimating uncertainty. Treating them as independent gave 24% false alarms here.

**What is a sample ratio mismatch?**

We planned equal groups and saw 9,512 versus 10,071. A split that uneven is rare by chance. Pause and check assignment, crashes and missing logs before trusting the results.

**The interval contains zero. What do you say?**

“We could not show a difference.” Not “there is none”: with 2,000 customers, a real gain of two points is missed in two of three experiments.

**Shadow and canary?**

**Shadow**: the new version sees real traffic, nobody sees its answers. **Canary**: 5% of the customers, then more. The rule for stopping is written down beforehand.

**What is CUPED for?**

It takes out what each customer's past already explains. The comparison becomes sharper without a single customer more.

### [Day 15](../days/15_a_smaller_cheaper_model/day15.ipynb) · Cheaper, without getting worse

**How much memory does a model need?**

Number of parameters × bytes for each. 4.67 billion × 2 bytes (16 bits) = 8.7 GiB. In 4 bits a little over a third of that in practice.

**What is LoRA?**

Freeze the base model and train two small matrices for each weight matrix we choose to adapt. In our run we trained about 1.3% as many parameters as the base model has. We save the changes as an adapter.

**How does a prompt cache save money, and how do you break it?**

The server reuses its work on an identical *beginning*. So: fixed things first, changing things last. Whoever changes something in the middle pays for everything behind it.

**Is a difference of three questions in 640 real?**

No. Ask the same model twice, and 11 answers change by themselves, some for the better, some for the worse. With that much noise, three more or three fewer say nothing.

**Which questions teach a model something in reinforcement learning?**

Those it sometimes gets right. Always right or always wrong gives every attempt the same reward. Here only 16% of the questions were useful.

## Week 4 · Keeping it alive

### [Day 16](../days/16_instructions_in_a_filing/day16.ipynb) · Somebody hid instructions in a document

**What is prompt injection?**

Instructions hidden in data: a web page, a file, an e-mail. For the model everything is text, so it cannot be sure which words are yours.

**What is the real defence?**

Assume that the model has been fooled, and limit what it can do: no dangerous tool, identity from the session, a person confirms, code compares the draft with the customer's own words.

**Which three things together let data leak?**

Private data, text from strangers, and a way to send something out: the “lethal trifecta”. Take one of the three away.

**A guard catches 98% of attacks and wrongly blocks 1.7%. One message in 1,000 is an attack. It rings. How likely is an attack?**

About 5%: one real attack against 17 ordinary people. So a block must be gentle.

**What do you ask when a guard scores 98%?**

Who wrote the test? Ours caught 98% of our own attacks and 52% of other people's.

### [Day 17](../days/17_the_process_dies/day17.ipynb) · The process dies in the middle of an order

**What is an idempotency key?**

A number that belongs to one decision and is sent with every attempt. The other side remembers its answer for each number, so trying again cannot buy twice.

**Where must the key come from?**

Create the key once for the customer's decision, then save it for retries. Here we use the conversation ID and draft ID. Generating a new random ID on every attempt would defeat the check.

**A request timed out. Did it fail?**

You do not know. It may have gone through and only the answer was lost. Ask, or repeat it with the same key.

**What does a checkpoint give you, and what does it demand?**

After a crash the run goes on at the last saved step. In return every step must be safe to run twice.

**Five orders at once: how do you prevent overspending?**

Look and act in one step: under a lock, or in one conditional update in the database. If all look first, all will buy.

### [Day 18](../days/18_more_customers_want_a_person/day18.ipynb) · More customers ask for a person

**A rate has gone up. Which two causes do you separate first?**

**Mix**: other customers came. **Rate**: the same kind of request went worse. The change can be split exactly into the two.

**Why cut a number into slices?**

An average hides a small group in deep trouble. Cut by customer, kind of request, version and day.

**The first three questions in an incident?**

What changed? Since when? For whom? Put the start of the trouble next to releases, new data and traffic.

**Before you roll something back, what do you say out loud?**

What you expect the number to do. Here: it will fall to 10.5%, not to 7.8%, because the demand has changed.

**What belongs into a post-mortem?**

What happened, who was hit, the cause, what was done, and the test that would have caught it. No names, no blame.

### [Day 19](../days/19_a_bad_day_at_the_provider/day19.ipynb) · A bad day at the model provider, and a release that looked fine

**What is a cascade?**

The small model answers first. When code sees a warning sign, the large one gets the question. Here: half of the gap closed for under half of the large model's tokens.

**When do you retry, and when do you switch to a backup?**

Retry a short hiccup: few times, with growing, slightly random pauses. When capacity is gone, switch at once; retries only lengthen the queue.

**Response times improve during an outage. Why?**

Failing is fast. Watch the share of finished conversations first, and measure speed only on those.

**What does status 200 tell you?**

That something was delivered, not what. So watch the content: the share of replies with a tool call, with raw code, or empty.

**What must a release check cover?**

Every job of the product, the bad end of the interval, and the list of cases that always worked before and never do now.

### [Day 20](../days/20_one_agent_or_several/day20.ipynb) · One agent, or several?

**What is a team of agents made of?**

Somebody who hands out the work (a planner or a supervisor), researchers with an empty conversation and one task each, and somebody who writes the answer. In code these are functions that call a model.

**How can a team fail in a way that one agent cannot?**

At the hand-off. Something in the question never reaches the one who does the work, and nobody notices. So pass on the user's own words, and pass back fields: value, unit, period, source.

**Eight agents are each right 88% of the time. How often are all eight right?**

0.88 to the power of 8, about 36%, if they fail independently. So a question that needs many parts suffers more from a team than the accuracy of one part suggests.

**When can several agents help?**

When the work falls into parts that do not need each other's results, and the user's own words reach everybody. Ours then got 107 of 120 comparisons right instead of 88. When each step needs the one before, a team only adds cost.

**What do you compare a team with, to be fair?**

Compare against one agent with the same model, tools and spending limit. Repeat each setup with settings held fixed. Three attempts are a useful extra comparison, but in our eight-company test they cost more than either team.

**Why do you write down the decision rule before the test?**

Afterwards every result can be explained the way somebody likes it. The rule says beforehand how much better, dearer or slower is acceptable.

## Week 5 · The wheel

### [Day 21](../days/21_sixty_out_of_five_thousand/day21.ipynb) · Five thousand conversations, and time for sixty

**Five thousand conversations, time for sixty. Which ones do you read?**

Two piles: forty with a sign of trouble (edited, rejected, asked again, complained) and twenty in which all seems well. The first finds faults quickly, the second finds those that leave no sign.

**You read mostly suspicious conversations. How do you still say how often things go wrong?**

Give each pile its real weight: share of the pile × share wrong in it, added up. In one pot the suspicious ones would count far too much.

**Why is a thumbs down not enough?**

Its precision is high: nearly all are faults. Its recall is low: most faults never get one. And it shows what makes people angry, not what happens most: ours pointed to the wrong kind.

**What do you write down when you read a failed conversation?**

The first thing that went wrong. What comes later usually follows from it. Then count the kinds.

**A model reads your log and calls a good conversation bad. Why?**

It only knows what you show it. Ours saw a draft and then an order, not the click between them, and reported that we trade without asking. Show it the account and the clicks, ask one precise question, and check its verdicts against conversations that people have read.

**Which mistake do you repair first?**

The one that saves most per day of work: times a week × cost each time ÷ days. Safety does not queue.

### [Day 22](../days/22_what_would_have_been_right/day22.ipynb) · What would have been right?

**What belongs to an exam question for an agent?**

The words, the state of the world at that moment (account, prices), what would be right, and where it comes from. Without the state nobody can ask it again.

**Why are clicks a bad answer key?**

They describe the customer: some confirm without looking, some change their mind about a perfect draft. Whether the draft fits the words is another question.

**How do you choose the questions?**

Some of every kind, enough of the rare dangerous ones. For the total each kind is weighted with its share of real traffic.

**How do questions leak into training?**

Through the same customer, and through sentences that are nearly the same. Split by customer, and take out near-duplicates of the exam.

**What stands on a data card?**

Where the data comes from, how it was chosen and changed, who wrote the labels, the known gaps, and what must not be done with it.

**You have written a rule or a judge that marks answers. How do you check it?**

Read what it calls right as well. Too strict gets noticed, because it annoys you. Too kind stays: ours accepted “I cannot place orders” as an answer to “sell once it is above 190”.

**The assistant says $997.66, right is $998.66. How do you mark it?**

Wrong. An amount has to agree as far as it is written out. “About $999” would be right.

### [Day 23](../days/23_repair_the_code_or_train/day23.ipynb) · Repair the code, or train the model?

**Change the prompt, the tools, or the model?**

Ask which kind of mistake it is. Calculations go to code, rules into the prompt, a skill that would take a page of prompt into training. What must never happen gets a check behind the model.

**Why did a more powerful tool make the agent worse?**

Four fields for an amount are three more chances to pick the wrong one. “Dump 40” became 40 percent. One tool, one job, few fields.

**New instructions raised the score by 25 points. What do you check before anybody gets them?**

What they broke. “Act right away” cured the needless questions, and 18 of 1,200 customers got an order that they had not asked for. Count the harmful mistakes separately, and put a check in code behind the model.

**An optimizer has written a better prompt than you. Do you ship it?**

After reading it. It writes rules for the mistakes it was shown, says nothing about what already worked, and picks up names and contradictions from the practice data that no score notices. Then the whole exam again.

**Which conversations may a model learn from?**

Checked ones, some of every kind, without what code wrote, without changes of mind, without anything close to the exam. And what the model never got right is not in the log: let it try again until a check passes.

**You trained once, and the new model is 3 points better. Is it better?**

We don't know yet. Draw the data and train again with other random numbers, a few times, and use the same exam. Our three random groups lay 5 points apart. Write down first what would convince you, and show every run.

**Is a customer's edit a correction?**

Compare both drafts with the original request. If only the revised one matches, count a correction. If only the first matches, the customer changed their mind. If we cannot read the request or neither matches, ask a person.

**What does a prompt registry give you?**

Every wording has a number that never changes, and a name such as `production` points to the one in use. Going back is one line.

### [Day 24](../days/24_who_still_has_to_look/day24.ipynb) · Better for whom, and who still has to look?

**How do you compare two versions of an agent?**

Same questions, pair by pair: how many were won, how many lost, and whether the interval of the difference stays above zero. Then read every loss.

**You checked 14 groups and one got worse. What now?**

Read the losses and test new examples. Checking 14 groups gives chance more opportunities to produce a striking result. Our eight losses were eight repeats of one abbreviation, “bp”.

**None of 200 attacks worked. How safe is it?**

The true rate may still be about 3 ÷ 200 = 1.5%. So never rely on the model alone: a check and a person stand behind it.

**Better instructions made the agent easier to fool. Why, and what do you do?**

“Act right away” does not say on whose word. So test every version with messages that carry somebody else's order, and put a check in code behind the model. That check can be fooled as well: ours took pasted text for the customer's words.

**The model says it is 99% sure. Do you believe it?**

Ask what the number measures. For us it was the minimum token probability. In the lowest group that averaged 39% while 84% of drafts were right. Calibrate against checked outcomes before setting a threshold.

**Which actions may an agent take without a person?**

Where the chance of a mistake is below cost of a look ÷ cost of a mistake. Measure it with two witnesses that work differently, such as rules and the model's own probability, and let a person look where both are in doubt. A random part of the rest is still looked at.

### [Day 25](../days/25_two_weeks_live/day25.ipynb) · Two weeks live

**How do you split traffic between two versions?**

By customer, with a number computed from the id, so that everybody stays with one version. First check that the split came out as planned.

**What is a canary release good for?**

A canary limits exposure while we look for problems. A balanced split often gives a more precise comparison for the same amount of traffic, but you can compare unequal groups too.

**Why not count every visit?**

Visits of one customer often resemble each other. Count customers, otherwise the interval can be too narrow, and you see differences that are none.

**The numbers fall and nobody released anything. First question?**

Did the score on the fixed questions drop too? If so, check the system first. If it held steady, read the new requests. The fixed set may also have missed a system problem.

**What is wrong with a check that has worked for months?**

It knows the world of the day on which it was written. Count what it refuses, read some of it every week, and let it say “cannot tell” rather than guess.

**How do you prepare for requests that nobody has thought of?**

No exam covers them. Let the system notice that it does not know: two witnesses that work differently, such as rules and the model's own probability, and a person where both are in doubt. How long that queue is, is also an alarm.

**You gave the agent one more tool, and requests that used to work got worse. Why, and what do you do?**

The model takes it for jobs that are not its own. The average hides that, so look at every kind of request by itself. Telling it in the description may not help; ours did not. Showing it did: training examples with the tool on the list and left alone. And ask how sure it was of choosing the tool, not only of the number it copied.

**Explain the data flywheel.**

Read what customers write, turn mistakes into exam questions, repair with the simplest means that works, prove it on the old and the new exam, release step by step, watch, and read again.
