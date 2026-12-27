# What is done, and what is not

[中文](ROADMAP.zh-CN.md) · [Back to the tutorial](../README.md)

A tutorial about honest measuring should be honest about itself. “Done” means: the code is here, tests check it, and a day or an experiment shows it.

## Done

| What | See it |
|---|---|
| An assistant that takes orders: the model drafts, the customer confirms, code checks and buys | [day 1](../days/01_one_conversation/day01.ipynb), [how it works](how-it-works.md) |
| Two firms on one system, several users per firm, an adviser with two clients; nobody can open somebody else's account or conversation | [day 1](../days/01_one_conversation/day01.ipynb), `tests/test_graph.py` |
| Confirming twice buys once, also when two clicks arrive at the same moment or the program dies in between | [day 17](../days/17_the_process_dies/day17.ipynb) |
| 200 simulated customers with secret intentions, so that the truth is known | [day 5](../days/05_a_day_of_customers/day05.ipynb) |
| Search over 84 real reports, with the filter on “who may see this” *inside* the search | [days 6 and 7](../days/06_is_the_answer_in_there/day06.ipynb) |
| A research agent over 3,117 reports with point-in-time answers | [day 11](../days/11_read_the_failures_first/day11.ipynb), [experiment 06](../notebooks/06_research_baseline.ipynb) |
| Checks for invented figures, and their limits | [day 8](../days/08_did_it_make_that_up/day08.ipynb) |
| Long-term memory that writes down only what the customer said about themselves, and really deletes | [day 10](../days/10_a_memory_nobody_asked_for/day10.ipynb) |
| Guards, tried with 1,071 invented attacks and with a model that is completely fooled | [day 16](../days/16_instructions_in_a_filing/day16.ipynb) |
| Judges that are examined before they judge | [days 12 and 13](../days/12_be_the_judge/day12.ipynb) |
| Trained models: a small research model, the search, three small helpers. Each with the recipe it was made from | [the experiments](../notebooks/README.md), [model card](model-card-student.md) |
| Cheaper serving: 4 bits, one server for two jobs, a second provider | [day 15](../days/15_a_smaller_cheaper_model/day15.ipynb), [day 19](../days/19_a_bad_day_at_the_provider/day19.ipynb) |
| Teams of agents on the same exam as the one agent: with a plan, with a supervisor, and with code that hands out the work | [day 20](../days/20_one_agent_or_several/day20.ipynb), [experiment 23](../notebooks/23_one_agent_or_several.ipynb) |
| One turn of the wheel: a week of the log is read, becomes an exam, leads to repairs of the instructions, the tools and the model, and to a release that is watched for two weeks | [days 21 to 25](../days/21_sixty_out_of_five_thousand/day21.ipynb) |

## Open

Good first projects if you want to build something yourself. Each has a test that would show it works.

| What is missing | It works when |
|---|---|
| The guards and the memory are not switched on in the chat | the trading days (experiment 02) come out as before, with both switched on |
| A limit per firm: one firm sends 100 requests at once and everybody else waits | the other firm's waiting time stays what it was |
| A person has to approve large orders, and can only look at 20 an hour | the threshold follows from the cost of a mistake and the capacity, and a random sample of the others is checked |
| Very long conversations are kept whole | a summary at a fixed point costs less, and the same number of customers is served |
| “Forget that” does not reach the recordings and the training data | a search for the value finds nothing anywhere |
| The price list per firm, and the bill | the sum over all firms equals the provider's bill |
| Questions from real people instead of invented customers | |

Found a mistake, or something you did not understand? Please [open an issue](https://github.com/xinglin-li/ai-agent-engineer-tutorial/issues). Things that were unclear to you are unclear to others as well.
