# Model card: tradeassist-student

Last updated: 2026-12-24

[Back to the tutorial](../README.md) · [回到教程](../README.zh-CN.md)

**What a model card is:** the leaflet in the medicine box. What is in it, what it is for, what it must not be used for, and how well it works. Everybody who trains a model should write one.

> **中文说明。** 模型卡就像药盒里的说明书：里面是什么、用来干什么、不能干什么、效果怎么样。训练过模型的人都该写一份。下面这张说的是教程里那个做研究的小模型，权重没有公开，做法全在 [notebook](../notebooks/10_student_sft.ipynb) 里。最要紧的三条：它只能用来做研究，**别拿它接单**；它答错的时候，用的常常是真的数字，所以“查有没有来源”抓不住；第 2、3 版（强化学习）没有明显变好，没有采用。另外，自己出的 100 道题里有 4 个答案键是错的（[第 11 天](../days/11_read_the_failures_first/day11.zh-CN.ipynb)），这一页的分数都是修键之前判的：修好以后每个版本各多 4 分，差距不变。

This one describes the small research model of the tutorial (days [11](../days/11_read_the_failures_first/day11.ipynb), [15](../days/15_a_smaller_cheaper_model/day15.ipynb) and [19](../days/19_a_bad_day_at_the_provider/day19.ipynb)): a LoRA adapter for Qwen3.5-4B, that is, a small file of extra numbers that is added to a free model. With tools it searches the reports companies file with the SEC, reads them, looks up reported figures, calculates, and submits an answer with its source. The weights are not published; the [notebook](../notebooks/10_student_sft.ipynb) shows how they were made.

| | |
|---|---|
| Version in use | `tradeassist-student@1`, recipe `c34d9ffdb8ee` |
| Base model | Qwen/Qwen3.5-4B, revision `851bf6e806ef`, Apache-2.0 |
| Method | LoRA (rank 32, alpha 64, dropout 0.05) on the attention, linear-attention and MLP projections; 60.9M trained parameters, 1.3% of the model |
| Training data | 1,111 research conversations by a 30B open-weight teacher, kept only when code graded the answer right; 9 were too long and dropped, 55 held out for validation |
| What is learned | the assistant's turns only: tool calls and the submitted answer, 11.7% of the tokens |
| Training | 2 epochs, 262 steps, learning rate 1e-4 with a cosine schedule, batch 1 with 8 accumulation steps, bf16, one A100 |
| Code | [10_student_sft.ipynb](../notebooks/10_student_sft.ipynb) |

## Intended use

Research questions about US public companies, answered from filings, inside this project's research graph and with its
tools. Serve it as an adapter and name it only on research requests
([21_adapter_per_request.ipynb](../notebooks/21_adapter_per_request.ipynb)).

**Do not use it for the trading chat.** Every training turn was a tool call, so it almost never answers in words. In
360 simulated trading sessions it completed 225, against 351 for the base model, and it drafted an order in 91 of the 173
sessions where nobody had asked for one.

## Results

Right means submitted, and the final value matches the answer key.

| Test set | Untrained | This model | Teacher (30B) |
|---|---|---|---|
| Filing questions built from XBRL facts, 100 held out | 86 | 94 | 95 |
| Hard multi-step questions, 77 held out | 26 | 36 | 53 |
| 640 fresh questions (563 filing, 77 hard) | not run | 557 (87.0%) | not run |

- The gain over the untrained model is +8 points [+3, +14] on filing questions and +13 points [0, +25] on hard ones.
- Running the same model twice on the 640 questions changes 11 of them, some for the better, some for the worse. So a difference of a few questions says nothing.
- A stricter grade needs the answer key and a judge model to agree. By that grade this model gets 117 of 177, the untrained model
  109 (+4.5 points [−1.1, +10.2]) and the teacher 141. It also needs 31,000 tokens per question instead of 69,000.
- [Notebook 10](../notebooks/10_student_sft.ipynb) and [notebook 13](../notebooks/13_student_grpo.ipynb) print 37 hard questions for this model, not 36. The code that did the marking had a mistake, which was repaired afterwards; the numbers on this page were counted again.
- Before any training, repairing the tools took the untrained model from 21 to 109 of the same 177 questions (+50 points [+42, +57]).
- Four of the 100 keys for the filing questions were wrong: they rested on a part of the company's revenue. We noticed because every version gave the same “wrong” answers ([day 11](../days/11_read_the_failures_first/day11.ipynb)). All numbers on this page were marked before that. With the repaired keys the first line reads 90, 98 and 99; the differences stay the same.

## Known limits

- **Wrong answers with real numbers.** 32 of its 54 wrong answers in one test used only figures its tools had returned: the wrong
  year, the wrong line, or the opposite conclusion. A check that every number has a source does not catch these.
- **It can invent an input.** In one run it made up a bond price, sent it to the calculator, and the result looked sourced.
- **Shortened context.** It was trained on full tool results. With old results removed it repeats calls and answers fewer
  questions right ([18_trimmed_context.ipynb](../notebooks/18_trimmed_context.ipynb)).
- The questions come from public datasets and XBRL facts, not from real users.

## Versions

| Version | What changed | Outcome |
|---|---|---|
| 1 | supervised fine-tuning on graded teacher runs | in use for research |
| 2 | GRPO on top of version 1, first try | no gain (125 of 177 against 130); not used |
| 3 | GRPO, training environment matched to the test | 135 of 177 against 130, +2.8 points [−1.1, +6.8], a third more tokens; not used |
| 4 | version 1's recipe with 275 of the product's own sessions mixed in | passes the release check, but lost one wording ("px SPY"); kept in reserve |

A 4-bit copy for serving (W4A16) matched version 1 on the 640 questions: 560 right, +0.5 points [−1.1, +2.0], with 3.0 GiB
of weights instead of 7.9 ([15_student_quantized.ipynb](../notebooks/15_student_quantized.ipynb)).
