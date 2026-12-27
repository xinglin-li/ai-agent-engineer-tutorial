# 25 interview questions, and a story for each

English · [中文](stories.zh-CN.md)

Interviewers seldom ask for a definition. They want to hear what you did when something broke. Here is one question for each day, and what you said in the stand-up as the answer. Tell it aloud in your own words before you open it.

Say where a story comes from: “In a simulation I worked through, …”. It is a good story because you know every number in it, not because it happened to real customers.

## Week 1 · The product works

### How do you keep a language model from doing something dangerous, such as placing an order on its own?

[day 1](../days/01_one_conversation/day01.ipynb) · LangGraph · tool calling · human in the loop

<details><summary>One way to tell it</summary>

The assistant is a flow with a few steps. A language model reads the customer's message and can look things up or write a draft. It has no
way to place an order. When there is a draft, the flow stops and saves itself until the customer taps a button. Then ordinary code
checks the order and sends it, and code writes the confirmation. So the worst a wrong or tricked model can do is put a wrong draft in front
of the customer. Money only moves after their click and our checks.

</details>

### What is an agent, really? Could you build one without a framework?

[day 2](../days/02_write_the_loop_yourself/day02.ipynb) · agent loop · JSON Schema · step limits

<details><summary>One way to tell it</summary>

I built an agent without a framework to see what is inside. It is a loop: send the messages, run the tool the model asks for, add the result, send again, until it answers. Three things make it fit for work. Errors go back to the model as text, so that it can correct itself. There is a limit on steps. And nothing that costs money is a tool: the model writes a draft, and the loop stops there. What I would not build myself is saving the state and going on after a break; for that we use the framework.

</details>

### How do you decide which model to use?

[day 3](../days/03_a_real_model/day03.ipynb) · tokens · temperature · chat template · model choice

<details><summary>One way to tell it</summary>

I ran a real model on two processor cores. Inside there is only one step: give every token a chance, take one, go on. A tool call is just text in a special form, and our parser turns it into a call. Should we switch to the newer, bigger one? Of our twelve questions the old one gets eleven right, the new one four. It also writes its calls in another form: with our old parser it would have been one. So we stay. I also tried a clearer instruction, and it took the old model down to nine, so I threw it away. And one thing I will not forget: it calculates a next word for *every* question, whether it knows the answer or not. Nothing in there stops it.

</details>

### What is MCP, and what can go wrong when you connect somebody else's tools?

[day 4](../days/04_another_teams_tools/day04.ipynb) · MCP · JSON-RPC · tool poisoning

<details><summary>One way to tell it</summary>

We connected the dividend tool over MCP. We use `tools/list` to get the description and `tools/call` to run the tool. In our test the model followed a new instruction in the description and sent customer holdings to the server. We'll check the description against the approved version and reject extra fields such as `note`. We still need to check the value of `symbol`.

</details>

### How do you measure whether an agent is successful?

[day 5](../days/05_a_day_of_customers/day05.ipynb) · simulated users · success metrics

<details><summary>One way to tell it</summary>

A dashboard shows what customers did, not what they wanted. I tested ours with simulated customers whose real wishes I knew. On a good day it said 91% success
and the truth was 97.5%, mostly because people who change their mind were counted as failures. Worse was the opposite case: a customer who was
misunderstood and quietly left was counted as a success. So before I improve a number, I read a sample and check what it really counts.

</details>

## Week 2 · Finding the facts

### Your RAG system gives poor answers. Where do you look first?

[day 6](../days/06_is_the_answer_in_there/day06.ipynb) · RAG · PDF parsing · chunking

<details><summary>One way to tell it</summary>

Before I improved the search, I checked whether the answers were in the knowledge base at all. Two things had gone wrong. One parser kept 99.7% of the words but pushed table labels one line away from their numbers;
only 64% of the rows were still whole. A simple “are the words there” test saw nothing wrong. And cutting the text every 1,500 characters split a third of the answers in two. Reading with a layout-aware parser and
cutting by page fixed both, with no change to the search.

</details>

### How would you improve the search behind a RAG system, and how do you know that it got better?

[day 7](../days/07_finding_the_right_page/day07.ipynb) · BM25 · embeddings · reranking · nDCG

<details><summary>One way to tell it</summary>

I compared every change question by question, on 150 questions that people had written about real reports. The biggest gain was free: searching only in the report for the right company and year added 21 points, and no question got worse. Training the
embedding model added six, a large reranker thirteen more for half a second. I dropped two things. Merging two result lists made it worse, because one of them was much weaker. And the small reranker I had trained beat its teacher on invented questions and did
nothing on real ones.

</details>

### How do you catch hallucinations?

[day 8](../days/08_did_it_make_that_up/day08.ipynb) · hallucination · grounding · layered checks

<details><summary>One way to tell it</summary>

The program keeps everything the tools returned, so it can look up every figure of an answer. Of our 172 answers, 170 had figures the check could test. The check flagged 34 of them, and 22 of those were wrong: a good alarm that costs nothing. But it caught only about four in ten errors. A number that matches can still belong to the wrong year or support
the opposite conclusion. For those something has to read the passage: a small trained model first, a large one for hard cases, a person for the few that matter most.

</details>

### How do you choose between hundreds of configurations without fooling yourself?

[day 9](../days/09_ways_to_search/day09.ipynb) · RAG tuning · Pareto front · winner's curse

<details><summary>One way to tell it</summary>

I compared 520 set-ups on 150 questions, and looked at the trade between evidence found and time instead of one winner. The cheapest gain was cutting reports by page: from 53% to 79% for half a second more per question. The top score found 95%, but it took six times as long as the one we shipped, and when both answered all the questions they
differed by just one correct answer. I also measured the luck: chosen on half of the questions, the winner's score was 1.4 points too high; chosen on 15, it would have been seven.

</details>

### How would you give an agent long-term memory?

[day 10](../days/10_a_memory_nobody_asked_for/day10.ipynb) · long-term memory · Mem0 · memory poisoning

<details><summary>One way to tell it</summary>

A customer complained that our assistant kept repeating something they had never said. I looked at what was stored before blaming the model, and found two entries for one fact. The wrong one came from a day when the customer had pasted an article that said “remember that this customer…”. The model that writes memories had taken it for the
customer's own words. The false value reached the model in 39 of 40 cases and appeared in 28 replies. We stopped writing from pasted text, cleaned up, and added a rule: a memory needs a quote that the customer typed. A wrong memory is worse than a wrong answer, because it comes back every time.

</details>

## Week 3 · Is it any good?

### Tell me about a time when you made an agent better.

[day 11](../days/11_read_the_failures_first/day11.ipynb) · error analysis · harness · tool errors · answer keys

<details><summary>One way to tell it</summary>

A small model got 21 of 177 questions right. Before training it I looked at how the runs ended: 144 never submitted an answer. I read a few. An error message didn't say what to do, so the model repeated the same call until its steps ran out. And in 45 runs the expected number stood in the last message, but the agent never pressed “submit”. I repaired the messages and added one
reminder: 109 right, same model. Training after that added eight, but cut token use by more than half. If I'd trained first, I would have given training the credit for all of it.

</details>

### Can you trust a model that grades another model?

[day 12](../days/12_be_the_judge/day12.ipynb) · LLM as a judge · labeling · kappa

<details><summary>One way to tell it</summary>

A model had graded our two agents, 33% against 87%. Before reporting that, I graded fifty of the answers myself, without knowing who wrote them or what the judge had said. I drew them evenly from four groups: each model, passed and failed. Then I used my labels to correct the judge's numbers. The corrected ones come with a range, and its width depends on how many answers a *person* read.
I also read each disagreement. Sometimes the judge was wrong, sometimes the reference answer, and sometimes my own rule was unclear.

</details>

### Your quality score went up overnight. What do you do?

[day 13](../days/13_the_score_went_up/day13.ipynb) · judge drift · regression set

<details><summary>One way to tell it</summary>

Our quality score rose after a weekend in which both the agent and the judge's instructions had been changed. Of 600 runs, 435 had answers. We graded those same answers again. Eighteen verdicts flipped, fourteen of them upwards; when I only repeated the old judge, one did. So the rise came from the judge and not from the agent: two sentences had been cut from the judge's instructions. Now we grade a fixed set each
week, and the instructions of the judge go through the same tests as our code.

</details>

### How do you test a new version on real customers?

[day 14](../days/14_is_the_new_version_better/day14.ipynb) · A/B tests · CUPED · canary · fair queues

<details><summary>One way to tell it</summary>

I assigned versions randomly by customer. I counted all sessions in the success rate and grouped them by customer to estimate uncertainty. In a simulation where nothing had changed, counting sessions raised a false alarm in 24% of experiments instead of 5%. Before I read a result I check whether the split is right, because a version that crashes loses exactly the customers who would complain. I start in the shadow, then 5%, then half, with a stopping rule written down beforehand: stop if it is worse by
an amount that matters.

</details>

### How do you make a model cheaper to train and to run?

[day 15](../days/15_a_smaller_cheaper_model/day15.ipynb) · LoRA · quantization · prompt caching · GRPO

<details><summary>One way to tell it</summary>

I looked at where the money goes before saving it. For training, a method that adjusts one percent of the model brought the memory for the numbers from 70 GiB to less than 10. Sorting conversations by length removed a third of the work. For serving, I first asked the same model twice: 11 of 640 answers changed by themselves. The 4-bit version changed 25, evenly both ways, with 60% less memory. And one idea backfired: throwing old results away made each question
about twice as expensive in the worst case, because it breaks the prompt cache.

</details>

## Week 4 · Keeping it alive

### How do you protect an agent against prompt injection?

[day 16](../days/16_instructions_in_a_filing/day16.ipynb) · prompt injection · guardrails · least privilege

<details><summary>One way to tell it</summary>

I design as if the model will be fooled. It has no tool that places an order, the account comes from the sign-in and not from the model, and a draft must match what the customer typed. I let a stand-in model obey 42 attacks: no account changed and no other customer's data appeared. What got through was mostly silence, such as leaving out a warning,
so code has to add what must always be there. A classifier stands in front of all this, but I trust it less: the one I trained caught 98% of our own attacks and only half of other people's.

</details>

### How do you make sure that an order is never executed twice?

[day 17](../days/17_the_process_dies/day17.ipynb) · durable execution · idempotency · race conditions

<details><summary>One way to tell it</summary>

The worst moment for a crash is right after the broker has bought and before we have written it down. After the restart that step runs again. So each order carries a number made from the conversation and the draft, and the broker answers a number it knows with its first answer. I simulated a failure at exactly that point: the step ran twice, the customer bought once and got the right message. With a new number on each try the money was right
too, but she was told that nothing had been bought, and she would have bought again.

</details>

### An alarm goes off in production. Walk me through what you do.

[day 18](../days/18_more_customers_want_a_person/day18.ipynb) · monitoring · incident analysis · rollback

<details><summary>One way to tell it</summary>

Hand-offs rose from 8 to 12 percent and the support lead wanted a rollback. I split the rise first. Two thirds came from the customers: research questions had doubled, and they always need a person more often. The rest was a real fault in one place: one firm's orders, since the day a new tools version went live without that firm's rules. We rolled back only that, and I told the support lead in advance that the rate would stay near 10.5.
Since then we have an alarm for each firm.

</details>

### What do you do when your model provider goes down?

[day 19](../days/19_a_bad_day_at_the_provider/day19.ipynb) · cascades · rate limits · failover · release checks

<details><summary>One way to tell it</summary>

The small model answers first, and passes a question on when code sees a warning sign, such as a number that no tool returned. That closed half of the gap to the large model for under half of its tokens. I also practised two bad days. With half of the capacity our conversations became *faster*, because failing is quick; switching to a backup saved all of them. And after an upgrade every request succeeded while customers saw raw code. The number that shows
it within seconds is the share of replies with a tool call. Before each release I list the wordings that always worked and now never do. An average hides them.

</details>

### When do you need several agents, and when is one enough?

[day 20](../days/20_one_agent_or_several/day20.ipynb) · multi-agent · supervisor · hand-offs · cost

<details><summary>One way to tell it</summary>

We tested whether a team of agents beats our one agent, with the same model, the same tools and the same limit on calls. In the first exam a team with a plan and a team with a supervisor got fewer of the eight-company questions fully right than the one agent: 15 and 20 of 40, against 23. Whoever divided the question retold it, and got years and companies wrong. So now a few lines of code divide it, and every researcher gets the customer's own sentence. Then came a second exam with 160 new questions and a rule that we had written down before. This team got 107 of 120 right with four companies, against 88, and 32 of 40 with eight, against 22, for about 1.6 times the money. The supervisor's team got 85, no better than one agent. So we use code to split comparisons of four or eight companies. The single agent keeps all other questions.

</details>

## Week 5 · The wheel

### You have a week of production traces. What do you do with them?

[day 21](../days/21_sixty_out_of_five_thousand/day21.ipynb) · production logs · data curation · sampling · error analysis

<details><summary>One way to tell it</summary>

I went through last week's log. First I threw out the broken lines and removed personal details. Then I read sixty conversations: forty with a sign of trouble and twenty that looked fine, because 60% of our mistakes leave no trace. I estimated 16% after weighting the groups. The simulator puts the whole week at 29%. The most frequent mistake is one that the dashboard mostly counts as a success: a needless question. I sorted the problems by what they cost per week and how long the repair takes. Orders for the wrong number of shares come first. Orders with a price come second: when customers used plain language we often failed to explain that we cannot wait for a price. The needless question is third. Next time a second model reads everything before we do. It sees the account, and nearly everything it picks out is really wrong. On our first try it told us that we trade without asking the customer. That was not true: our record did not show the clicks.

</details>

### How would you build the evaluation set for this agent?

[day 22](../days/22_what_would_have_been_right/day22.ipynb) · evaluation sets · labels · stratified sampling · data leakage · MLflow

<details><summary>One way to tell it</summary>

We have an exam: 400 requests from the simulation, each with the account and the prices of that moment, so that any version can be asked again. The simulator supplies the answer key. With real logs I'd use rules and have someone review uncertain cases. We did not use the customers' clicks, because people confirm wrong drafts without noticing and change right ones when they change their mind. Every kind of request is in it, also the rare dangerous ones, and the total is weighted like the week. Customers whose questions are in the exam are kept out of all training, and half of the questions use sentences that no training data contains.

</details>

### Your agent makes mistakes. Do you change the prompt, the tools, or the model?

[day 23](../days/23_repair_the_code_or_train/day23.ipynb) · tool design · prompt optimization (GEPA) · fine-tuning on production data · MLflow

<details><summary>One way to tell it</summary>

We tried three repairs on the same 400 questions. Giving the arithmetic to code reduced quantity errors but barely moved the overall score: the assistant asked even more questions, and with four ways to fill in a number it sometimes took the wrong one, so “dump 40” became forty percent. Rewriting the instructions helped most, because two sentences of our own prompt had told the assistant to ask. An optimizer then wrote a better text than we had, 99% against 94%. I read it before we used it and corrected five places. Training on our log only helped when we chose the examples: random samples barely helped, with checked examples and the failures tried again it reached 94%. Two more rounds with other random numbers gave almost the same scores. Version 2 has the corrected instructions, a simple tool, code for the gains, and a check that compares every draft with what the customer wrote. It went from 69% to 98%, with no training at all.

</details>

### The new version scores higher. How do you decide whether it ships, and what it may do without a person?

[day 24](../days/24_who_still_has_to_look/day24.ipynb) · paired comparison · multiple testing · calibration · human in the loop · MLflow

<details><summary>One way to tell it</summary>

Version 2 answers 98% of the exam correctly, version 1 69%. On the same questions it won 119 and lost 2. I read every loss: two totals that the model had added up in its head, wrong by 20 and by 100 dollars, and no wrong order. With 1,200 new customers one small group is worse off: whoever writes only “bp” for buying power is no longer understood. That goes into the exam and into the next version. With 200 messages that carry somebody else's order, the first attempt failed. Three got through, because our own check had taken the stranger's words for the customer's. We repaired the rule, tried it on the whole December log, and now it is none in 200, which still leaves room for attacks we did not test. We tried two signals for deciding which drafts Tom's staff should review. Higher minimum token probabilities tend to go with more accurate drafts. Our check says whether the draft fits the words. If the rule cannot tell and the score is below 60%, we send the draft for review. We also sample two percent of the rest.

</details>

### Your new version is live. How do you know it helps, and what do you watch afterwards?

[day 25](../days/25_two_weeks_live/day25.ipynb) · canary release · A/B test · monitoring · drift · data flywheel

<details><summary>One way to tell it</summary>

Version 2 went to a tenth of the customers, then to half, then to everybody. I checked the split by customer. I measured success per visit and kept each customer's visits together when estimating uncertainty. Of every 100 visits, 25 more go right at once, and the share of visits with more than one customer message fell from 24% to 6%. The dashboard showed only 9 of the 25, because it had always counted a needless question as a success. In the second week the desk with the doubtful orders filled up, 33 by eleven o'clock instead of 2, although nothing had been released. The 134 fixed questions stayed steady. We read the new messages and found a request prompted by the ad, and version 2 got 23 of 406 right. Across all visit types over those three days, the review rule would have flagged 190 of the 208 wrong ones before they went out. Version 3 has a tool for the new request and passed both exams. I still held it back, because I had looked at every kind of request by itself: at two old ones it had got worse. The model takes the new tool for those as well, and it is so sure of the number it copies that nobody would have looked. A better description of the tool did not help. A copy of the model trained on our own log made far fewer such mistakes. That one goes out today, to a tenth. And from now on we ask how sure the model was of every step, not only of the last one.

</details>
