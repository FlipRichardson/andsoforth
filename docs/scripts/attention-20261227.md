# Review: 20261227-attention-3df4

Profile **standard**, 15 min, listener expert, banter playful, cold open on, cast duo.

**Source 1:** Attention Is All You Need (2017). Ashish Vaswani, Noam Shazeer, Niki Parmar, Jakob Uszkoreit, Llion Jones, Aidan N. Gomez and 2 more. https://arxiv.org/abs/1706.03762v7
OCR: 15 pages; main text 33,480 characters, appendix 1,099, references 7,103.

## Script checks

*Code checks on the script (final, step 5, SPEC 5), without an LLM. Turns are addressed as S3.4 (segment S3, fourth turn). What is left after the editor; step 6 handles some of it (numbers, long turns).*

- **question_run** (2): S4.30: Theo asks question after question (S4.30 onwards): an interview, not a conversation; S5.6: Theo asks question after question (S5.6 onwards): an interview, not a conversation
- **repeated_fact** (14): F6 in 5 segments (S2.5; S4.22, S4.23, S4.32, S4.33; S5.8, S5.9; S6.1, S6.5, S6.6; S8.1): say it once and refer back elsewhere, unless this is the same idea taught in another register (image, then arithmetic, then rule); F7 in 4 segments (S2.5; S3.1; S4.36, S4.37; S8.1): say it once and refer back elsewhere, unless this is the same idea taught in another register (image, then arithmetic, then rule); F18 in 2 segments (S4.7; S5.1, S5.2, S5.3): say it once and refer back elsewhere, unless this is the same idea taught in another register (image, then arithmetic, then rule); F19 in 2 segments (S4.8, S4.9; S5.2, S5.3): say it once and refer back elsewhere, unless this is the same idea taught in another register (image, then arithmetic, then rule); F13 in 2 segments (S4.12, S4.13, S4.14, S4.15, S4.16, S4.17, S4.18, S4.19, S4.20, S4.21; S5.4, S5.5, S5.6, S5.7): say it once and refer back elsewhere, unless this is the same idea taught in another register (image, then arithmetic, then rule); F16 in 2 segments (S4.23, S4.25; S5.8, S5.9): say it once and refer back elsewhere, unless this is the same idea taught in another register (image, then arithmetic, then rule); F10 in 2 segments (S4.30, S4.31; S6.3, S6.4): say it once and refer back elsewhere, unless this is the same idea taught in another register (image, then arithmetic, then rule); F11 in 2 segments (S4.31; S6.3, S6.4): say it once and refer back elsewhere, unless this is the same idea taught in another register (image, then arithmetic, then rule); F20 in 3 segments (S4.32, S4.33; S6.1, S6.2, S6.5, S6.6; S8.1, S8.7): say it once and refer back elsewhere, unless this is the same idea taught in another register (image, then arithmetic, then rule); F27 in 2 segments (S7.1, S7.4, S7.5, S7.8, S7.9; S8.1, S8.5): say it once and refer back elsewhere, unless this is the same idea taught in another register (image, then arithmetic, then rule); F30 in 2 segments (S7.1, S7.7, S7.9; S8.1, S8.5): say it once and refer back elsewhere, unless this is the same idea taught in another register (image, then arithmetic, then rule); F24 in 2 segments (S7.7, S7.10; S8.3): say it once and refer back elsewhere, unless this is the same idea taught in another register (image, then arithmetic, then rule); and 2 more
- **pet_phrase** (1): S9.10: 'Who would actually use this on Monday?' is how Theo disagrees, but the disagreement is planned for S7: is anything being contradicted here?
- **unplanned_number** (5): S1: 1 spoken as figures but not in the plan's spoken_numbers (twenty fourteen): say them in words or add them to the plan; S2: 1 spoken as figures but not in the plan's spoken_numbers (twenty seventeen): say them in words or add them to the plan; S5: 2 spoken as figures but not in the plan's spoken_numbers (ninety-nine point nine percent; sixteen and eight): say them in words or add them to the plan; S7: 3 spoken as figures but not in the plan's spoken_numbers (forty thousand; forty-one; forty-one point eight): say them in words or add them to the plan; S9: 3 spoken as figures but not in the plan's spoken_numbers (ninety-one point three; twenty fourteen; twenty-eight point four): say them in words or add them to the plan
- **numbers** (2): S5: 5 numbers in 248 words; by ear, about 2 per hundred words; S7: 8 numbers in 354 words; by ear, about 2 per hundred words
- **talk_share** (2): Nora speaks 65% of the episode (50 % +- 10); Theo speaks 35% of the episode (50 % +- 10)

## Fact check (step 5)

**Method.** The method is described correctly and completely enough to rebuild the core architecture in your head: six-layer encoder and decoder stacks, multi-head scaled dot-product self-attention (learned projections, dot products divided by sqrt(d_k), softmax weights, weighted sum of values), masked decoder self-attention, encoder-decoder attention, position-wise feed-forward networks with residual connections and layer normalization, and sinusoidal positional encodings, plus the O(1) sequential-operations and path-length argument from Table 1. Minor omissions (embedding weight sharing, dropout and label smoothing, beam search) do not impede rebuilding the core method. The one substantive gap is the cold open's 'never reads in order' (S1.3), which understates the decoder's auto-regressive masking — though the script states the masking correctly later (S4.31, S6.3, S8.8).

**Audit:** 86 claims in 84 turns: 82 correct, 1 misleading, 3 wrong.

4 findings, 4 applied to the final script:

- **S1.3** (misleading): A model that never reads in order (cold-open premise)
  - *Problem:* The paper's decoder is auto-regressive: it consumes previously generated symbols in order and its self-attention is masked so position i depends only on positions less than i (Section 3, p.2; Section 3.1, p.3). Only the encoder is fully parallel, so 'never reads in order' is false of the model as a whole.
  - *Now:* How does a model whose encoder never reads in order know what comes next, and why would that be faster to train? (F6, F11)
- **S3.1** (wrong): In every one of those systems attention sat alongside the recurrence, never instead of it
  - *Problem:* Section 1, p.2 says 'In all but a few cases [27], however, such attention mechanisms are used in conjunction with a recurrent network' — the paper itself allows a few exceptions, so 'every ... never' overstates and is contradicted by the paper's own caveat.
  - *Now:* Attention itself is not the novelty, it has been riding inside recurrent translators for years, aligning source and target words regardless of how far apart they sit in the sentence, but in nearly every one of those systems it sat alongside the recurrence, not instead of it. (F7)
- **S6.2** (wrong): A recurrent chain would need nine sequential steps just to carry the signal from the first word to the last
  - *Problem:* The example sentence 'The animal didn't cross the street because it was too tired' has eleven words (The, animal, didn't, cross, the, street, because, it, was, too, tired), and Table 1, p.6 gives recurrent maximum path length O(n), so first-to-last is about eleven steps, not nine.
  - *Now:* Heh, where a recurrent chain would need eleven sequential steps just to carry the signal from the first word to the last. And even my cat resolves which it we mean. (F20)
- **S7.1** (wrong): They report both quality and training compute for every competitor they cite, on both language pairs
  - *Problem:* Table 2, p.8 does not support 'every ... both': the ByteNet row has only an EN-DE BLEU (no training cost, no EN-FR), and the Deep-Att + PosUnk rows have no EN-DE entries. The table lines up quality and compute for the leading competitors, not for every cited model on both pairs.
  - *Now:* The verdict first: on the paper's own terms, yes, it works, and the cost comparison is fair, because they report quality and training compute side by side for the leading competitors on both language pairs. (F27, F30)

<details><summary>The whole audit</summary>

| Turn | Claim | Category | Verdict | Evidence |
|---|---|---|---|---|
| S1.2 | The paper's claim is a transduction model with no recurrence and no convolution, built solely on attention | method | correct | Abstract, p.1 (F1): 'based solely on attention mechanisms, dispensing with recurrence and convolutions entirely' |
| S1.3 | The model never reads in order | generalisation | misleading | Section 3, p.2: the decoder is auto-regressive, 'consuming the previously generated symbols as additional input when generating the next'; Section 3.1, p.3: masked decoder self-attention makes position i depend only on positions < i. Only the encoder is fully parallel, so 'never reads in order' is false of the model as a whole |
| S2.2 | Recurrent models preclude parallelization within a single training example, one token at a time | method | correct | Section 1, p.2 (F5): 'This inherently sequential nature precludes parallelization within training examples' |
| S2.4 | Memory caps batching across examples at longer sequence lengths, making the sequential chain the bottleneck | method | correct | Section 1, p.2 (F5): 'critical at longer sequence lengths, as memory constraints limit batching across examples' |
| S2.5 | The winning model never reads the sentence in order | generalisation | correct | In the training-speed context this holds: Table 1, p.6 gives O(1) sequential operations for self-attention, and with teacher forcing the masked decoder also computes all positions in parallel during training; sequential reading occurs only at inference in the decoder |
| S2.5 | Every word looks at every other word, and that is what makes it fast and better | cause | correct | Encoder self-attention is all-to-all (Section 3.2.3, p.5); speed from O(1) sequential ops / parallelization (Table 1, F20; Section 1); quality from reported BLEU (Table 2) and the shorter-path-length argument (Section 4, p.6-7) |
| S3.1 | Attention has been used inside recurrent translators, aligning source and target words regardless of distance | method | correct | Section 1, p.2: attention 'allowing modeling of dependencies without regard to their distance' (refs [2,19]), used with recurrent networks |
| S3.1 | In every one of those systems attention sat alongside the recurrence, never instead of it | generalisation | wrong | Section 1, p.2: 'In all but a few cases [27], however, such attention mechanisms are used in conjunction with a recurrent network' — the paper itself allows a few exceptions, so 'every ... never' is contradicted |
| S3.2 | Convolutional models compute all hidden states in parallel, but operations to relate two positions grow with distance, linearly in ConvS2S and logarithmically in ByteNet | result | correct | Section 2, p.2: 'grows in the distance between positions, linearly for ConvS2S and logarithmically for ByteNet' |
| S3.3 | The Transformer is the first model built on attention alone, connecting any two positions in a constant number of operations and training fully in parallel | method | correct | Section 2, p.2 (F7): 'the first transduction model relying entirely on self-attention'; Table 1, p.6 (F6/F20): O(1) sequential operations and path length |
| S4.1 | Attention maps a query and key-value pairs to an output (search-engine analogy) | term | correct | Section 3.2, p.3: 'mapping a query and a set of key-value pairs to an output'; analogy is framing, not a paper claim |
| S4.2 | A search engine returns a short list, not a blend — attention differs from hard retrieval | other | correct | Section 3.2, p.3-4: the output is a weighted sum of the values, not a discrete result list |
| S4.3 | Attention averages all the values with learned, differentiable weights; no result list, no string matching | method | correct | Section 3.2, p.3-4: weighted sum of values, weights from softmax of dot-product compatibility (Eq. 1) |
| S4.4 | Trusting the search-engine analogy past the weighted-sum point gets the method wrong | other | correct | Section 3.2: the method is a soft blend, so the analogy's break point is correctly identified |
| S4.5 | The method is a soft blend: the output is a weighted sum of the values | method | correct | Section 3.2, p.3: 'The output is computed as a weighted sum of the values' |
| S4.7 | With no recurrence, order must be injected separately: fixed sinusoidal positional encodings added to the input embeddings, wavelengths in a geometric progression | method | correct | Section 3.5, p.6 (F18): 'we must inject some information about the relative or absolute position'; sine/cosine, wavelengths geometric from 2π to 10000·2π |
| S4.8 | The sinusoidal encoding is what gives relative position | method | correct | Section 3.5, p.6 (F19) |
| S4.9 | Because PE(pos+k) is a linear function of PE(pos), the model can learn to attend by relative position | cause | correct | Section 3.5, p.6 (F19): 'we hypothesized it would allow the model to easily learn to attend by relative positions, since for any fixed offset k, PE(pos+k) can be represented as a linear function of PE(pos)' — the paper's stated reason |
| S4.10 | The attention weights are computed by scaled dot-product attention | method | correct | Section 3.2.1, p.4 (F12) |
| S4.11 | Scaled dot-product attention: dot products of query with all keys, each divided by sqrt(d_k), softmax into weights, weighted sum of values | method | correct | Eq. 1, Section 3.2.1, p.4: Attention(Q,K,V) = softmax(QK^T/sqrt(d_k))V |
| S4.12 | The division by sqrt(d_k) is a real component that needs justification | method | correct | Section 3.2.1, p.4 (F13) |
| S4.13 | Dot products grow with d_k; large scores push softmax into a saturated region with tiny gradients, so scaling counteracts this | cause | correct | Section 3.2.1, p.4 + footnote 4 (F13): dot product variance is d_k; 'pushing the softmax function into regions where it has extremely small gradients' |
| S4.14 | Request for a small numeric example of the scaling | example | correct | No claim about the paper; sets up the toy example whose premise is spoken in S4.15-S4.18 |
| S4.15 | Toy premise: two keys with dot products eight and four | example | correct | Premise stated in the script; these are the example's own numbers, not the paper's |
| S4.16 | Toy premise: key dimension sixteen | example | correct | Premise stated in the script; sqrt(16) = 4 |
| S4.17 | So we divide by four | example | correct | Arithmetic: 8/4 = 2 and 4/4 = 1 |
| S4.18 | The scaled scores are two and one | example | correct | Arithmetic: 8/4 = 2, 4/4 = 1 |
| S4.19 | The softmax gives about seventy-three percent and twenty-seven percent | example | correct | softmax(2,1): e^2/(e^2+e^1) = 7.389/10.107 = 0.731; e^1/10.107 = 0.269 |
| S4.20 | Even a clear favorite keeps a soft slice, not a hard zero | method | correct | Softmax weights are strictly positive for finite scores (Section 3.2.1) |
| S4.21 | The scaling keeps the scores where the softmax stays sensitive | method | correct | Section 3.2.1, p.4 (F13) |
| S4.22 | If every output averages all the values, the sentence gets smeared and resolution is lost | method | correct | Section 2, p.2 (F6): 'at the cost of reduced effective resolution due to averaging attention-weighted positions' |
| S4.23 | A single head suffers that averaging; the authors run several heads in parallel on learned projections | method | correct | Section 3.2.2, p.5 (F16, F14): 'With a single attention head, averaging inhibits this' |
| S4.24 | The heads are concatenated and re-projected | method | correct | MultiHead equation, p.5: Concat(head_1,...,head_h)W^O (F14) |
| S4.25 | Multi-head attention jointly attends to different representation subspaces at different positions | method | correct | Section 3.2.2, p.5 (F16) |
| S4.26 | Running several heads might cost more compute | method | correct | Question answered by F15: reduced per-head dimension keeps total cost similar |
| S4.27 | Each head works in a reduced dimension so the total lands about the same as a full-width head; eight heads of sixty-four dimensions each | number | correct | Section 3.2.2, p.5 (F15): h = 8, d_k = d_v = d_model/h = 64; 'the total computational cost is similar to that of single-head attention with full dimensionality' |
| S4.28 | The encoder stack surrounds the attention mechanism | method | correct | Section 3.1, p.3 (F8) |
| S4.29 | Encoder: stack of six identical layers, each with multi-head self-attention then a feed-forward network, in a 512-dimensional space, with residual connections and layer normalization around each sub-layer | method | correct | Section 3.1, p.3 (F8, F9, F17): N = 6, d_model = 512, LayerNorm(x + Sublayer(x)) |
| S4.30 | The decoder also exists as a stack of six layers | method | correct | Section 3.1, p.3 (F10) |
| S4.31 | Decoder: six layers, masked self-attention where each position attends only to earlier outputs, plus a sub-layer attending over the encoder output | method | correct | Section 3.1, p.3 (F10, F11): masking ensures predictions for position i depend only on outputs at positions less than i; third sub-layer attends over the encoder stack output |
| S4.32 | Question: what did deleting the chain buy | other | correct | No factual claim; answered in S4.33 |
| S4.33 | Any two positions are connected in a constant number of operations, with constant path length and constant sequential steps, so a whole layer runs in parallel | result | correct | Table 1, p.6 (F20): self-attention sequential operations O(1), maximum path length O(1); Section 2 (F6): constant number of operations |
| S4.34 | Question: per-layer comparison against recurrence | other | correct | No factual claim; answered in S4.35 |
| S4.35 | Self-attention layers come out cheaper than recurrent layers when the sequence length is smaller than the representation dimension, the usual case | result | correct | Section 4, p.7 (F21): 'self-attention layers are faster than recurrent layers when the sequence length n is smaller than the representation dimensionality d, which is most often the case' |
| S4.36 | The claim on the table is the first transduction model built entirely on self-attention | method | correct | Section 2, p.2 (F7) |
| S4.37 | Every word attends to every other directly; no recurrent layers, no convolutions; order injected by positional encodings | generalisation | correct | Encoder self-attention is all-to-all (Section 3.2.3, p.5) and decoder cross-attention covers all input positions; the decoder's own self-attention mask was already stated at S4.31; paper's framing: 'draw global dependencies between input and output' (Section 1) |
| S5.1 | Delete the positional encodings and the model becomes a bag of words, order gone entirely | method | correct | Section 3.5, p.6: with no recurrence and no convolution the model must inject position information 'to make use of the order of the sequence' (F18) |
| S5.2 | Word order comes from the positional encodings, not the chain | method | correct | Section 3.5, p.6 (F18, F19) |
| S5.3 | Because the encoding at any fixed offset is a linear function of the base encoding, the model can learn to attend by relative position | cause | correct | Section 3.5, p.6 (F19): paper's stated reason for choosing sinusoids |
| S5.4 | Toy premise: remove the scaling, raw dot products of sixteen and eight | example | correct | Premise stated in the script; example's own numbers, not the paper's |
| S5.5 | Unscaled, the softmax saturates, putting over ninety-nine point nine percent on the first key | example | correct | softmax(16,8) = 1/(1+e^-8) = 0.99966, i.e. 99.97% > 99.9% |
| S5.6 | Question: what does keeping the scaling do to those same scores | other | correct | No factual claim; answered in S5.7 |
| S5.7 | Scaled, the scores shrink to a manageable size, giving the same soft blend as the build, staying in the softmax's sensitive region | example | correct | With the paper's real head dimension d_k = 64, scale factor 8: 16/8 = 2 and 8/8 = 1, giving the 73/27 blend of S4.19; the conclusion (scaling prevents saturation) survives the paper's real values |
| S5.8 | Question: why run multiple heads instead of one | other | correct | No factual claim; answered in S5.9 |
| S5.9 | A single head loses nearly a full BLEU point on the dev set | number | correct | Table 3 row (A), p.9 (F32): h=1 gives 24.9 BLEU vs base 25.8, i.e. 0.9 BLEU worse |
| S5.10 | Learned vs fixed positional parameters were both tested | method | correct | Table 3 row (E), p.9; Section 3.5, p.6 (F37) |
| S5.11 | Fixed sinusoids against learned embeddings: twenty-five point seven against twenty-five point eight BLEU, nearly identical | number | correct | Table 3 row (E), p.9 (F37): 25.7 vs 25.8 BLEU (dev), 4.92 PPL both |
| S6.1 | The encoder reads the whole sentence at once, every position attending to every other in a single step | method | correct | Encoder self-attention: 'Each position in the encoder can attend to all positions in the previous layer' (Section 3.2.3, p.5); O(1) sequential operations (Table 1, F20) |
| S6.2 | A recurrent chain would need nine sequential steps just to carry the signal from the first word to the last | example | wrong | The sentence 'The animal didn't cross the street because it was too tired' has eleven words (The, animal, didn't, cross, the, street, because, it, was, too, tired); Table 1, p.6 gives recurrent maximum path length O(n), so first-to-last is about eleven steps, not nine |
| S6.3 | The decoder still writes left to right under masked self-attention, but its encoder-decoder attention lets each new word look at every source position at once | method | correct | Section 3.2.3, p.5: 'allows every position in the decoder to attend over all positions in the input sequence'; masking per Section 3.1 (F10, F11) |
| S6.4 | Generation stays sequential, but the looking back is fully parallel | method | correct | Auto-regressive decoder (Section 3, p.2) with parallel attention sub-layers (Table 1) |
| S6.5 | The constant-path connection means distance no longer costs extra steps | result | correct | Table 1, p.6 (F20): self-attention maximum path length O(1) vs O(n) recurrent |
| S6.6 | Prediction: long-range links stay learnable with no degradation over distance, and some heads should specialize in those links | result | correct | Section 4, p.6-7: shorter paths make long-range dependencies easier to learn; constant path length (Table 1); specialization confirmed in appendix (F39) |
| S6.7 | Appendix visualizations show individual heads specializing: a head linking 'making' to 'more difficult', others tracking 'its' back to its antecedent | result | correct | Appendix Figures 3-5, p.13-15 (F39) |
| S7.1 | They report both quality and training compute for every competitor they cite, on both language pairs | generalisation | wrong | Table 2, p.8 does not support 'every ... both': the ByteNet row has only an EN-DE BLEU (no training cost, no EN-FR), and the Deep-Att + PosUnk rows have no EN-DE entries; quality and compute are lined up for the leading competitors, not every cited model on both pairs |
| S7.4 | The big model scores twenty-eight point four BLEU on English-to-German, more than two BLEU above the best previously reported models, ensembles included | number | correct | Abstract p.1 and Section 6.1 p.8 (F2, F27): 28.4 BLEU, 'more than 2.0 BLEU' over best previous; Table 2: best previous ensemble ConvS2S 26.36, 28.4 − 26.36 = 2.04 |
| S7.5 | That margin is a chasm, more than two BLEU over ensembles | result | correct | Table 2, p.8 (F27): margin 2.04 BLEU over the best ensemble |
| S7.6 | On English-to-French it sets a new single-model record; the abstract says forty-one point eight and the results text says forty-one | number | correct | Abstract p.1 and Table 2 p.8: 41.8 (F3, F28); Section 6.1 p.8 text: 'a BLEU score of 41.0' (F29) — the discrepancy is reported accurately |
| S7.7 | The base model beats every published model and ensemble, while the best convolutional ensemble needed about twenty-three times the compute to land on a worse score | number | correct | Table 2, p.8 (F30, F31): base 27.3 EN-DE exceeds all listed models/ensembles (Section 6.1 p.8 says the same for EN-DE); 7.7·10^19 / 3.3·10^18 = 23.3; ConvS2S ensemble 26.36 < 27.3 |
| S7.8 | One single test set, no variance reported anywhere in the paper | result | correct | Table 2, p.8 reports newstest2014 only; the paper reports no variance or significance testing |
| S7.9 | Even so, the base model wins at a fraction of the compute, and a gap of more than two BLEU over ensembles is hard to call noise | result | correct | Table 2, p.8 (F27, F30, F31): base 3.3·10^18 FLOPs vs 7.7·10^19 for the best ensemble; big-model margin 2.04 BLEU |
| S7.10 | The base model got there in about twelve hours on a small cluster of GPUs | number | correct | Section 5.2, p.7 (F24): base models 100,000 steps ≈ 12 hours on one machine with 8 NVIDIA P100 GPUs |
| S7.11 | Shrinking the key dimension hurts too, beyond the single-head cost | number | correct | Table 3 rows (B), p.9 (F33): d_k = 16 gives 25.1 BLEU (dev) vs base 25.8 |
| S7.12 | On English constituency parsing with only about forty thousand training sentences it beats the BerkeleyParser where recurrent sequence models had failed | result | correct | Section 6.3, p.10 and Table 4 (F35, F36): Transformer 91.3 F1 (WSJ only, ~40K sentences) vs BerkeleyParser 90.4; 'In contrast to RNN sequence-to-sequence models [37], the Transformer outperforms the Berkeley-Parser' |
| S8.1 | No recurrence, every word attends to every other in one step, beating all ensembles on translation at a fraction of the compute, and parsing English without task-specific tuning on small data | generalisation | correct | Big model beats all Table 2 rows on both pairs (28.4 > 26.36 EN-DE; 41.8 > 41.29 EN-FR) at lower cost; Section 6.3, p.10: 'despite the lack of task-specific tuning our model performs surprisingly well' (F6, F7, F20, F27, F30, F35, F36) |
| S8.3 | The base model trains in about twelve hours on a small cluster of GPUs, and the big one in three and a half days | number | correct | Section 5.2, p.7 (F24, F34): base 100,000 steps / 12 hours; big 300,000 steps / 3.5 days, 8 P100 GPUs |
| S8.5 | Quality per unit compute jumps by an order of magnitude, since a single model now beats the ensembles that defined the state of the art | result | correct | Table 2, p.8 (F27, F30): base 27.3 BLEU at 3.3·10^18 FLOPs vs ConvS2S ensemble 26.36 at 7.7·10^19 — about 24× better BLEU per FLOP, i.e. at least an order of magnitude; single models beat all ensembles on EN-DE |
| S8.7 | The price of the constant-path design is quadratic cost in sequence length; restricting each position to a local neighborhood is the suggested fix | result | correct | Table 1, p.6 (F20): self-attention complexity O(n²·d); Section 4, p.7: restricting to a neighborhood of size r, path length O(n/r), 'future work' |
| S8.8 | The evaluation covers text only, with images, audio and video left as future work; generation is still sequential, one token at a time | result | correct | Conclusion, p.10: extend to 'modalities other than text ... such as images, audio and video'; Section 3, p.2: decoder generates 'one element at a time' (F4) |
| S8.9 | The big configuration has hundreds of millions of parameters and still took only days, and the authors released the training code | number | correct | Table 3 big row, p.9 (F34): 213 million parameters, 300K steps (3.5 days); Section 7, p.10 (F38): code at github.com/tensorflow/tensor2tensor |
| S9.1 | Attention was already bolted onto recurrent translators since twenty fourteen; the authors' move was deleting the recurrence around it | attribution | correct | Section 1, p.2: attention in conjunction with recurrent networks (Bahdanau et al. 2014, ref [2]); F1/F7: the Transformer dispenses with recurrence and convolutions entirely |
| S9.3 | Beating every previous model and ensemble in their comparison table | generalisation | correct | Table 2, p.8 (F27, F30): big model 28.4 EN-DE and 41.8 EN-FR exceed every listed model and ensemble on both pairs |
| S9.5 | They stopped reading sentences in order, every word just looks at every other word directly, and that single change made translation better and dramatically cheaper to train | cause | correct | Encoder reads input in parallel (Table 1, F20); the decoder's sequential generation was already stated at S8.8; the paper reports better BLEU (Table 2) and significantly less training time (Abstract, Section 6.1) |
| S9.7 | Twenty-eight point four BLEU on English-to-German, more than two points over the best ensembles at a fraction of their compute | number | correct | Table 2, p.8 (F27, F30): 28.4 vs 26.36 (2.04 margin); big model 2.3·10^19 FLOPs vs ConvS2S ensemble 7.7·10^19 |
| S9.9 | On English parsing with small training data, ninety-one point three F one, beating systems that recurrent models could not match | number | correct | Table 4, p.10 (F35, F36): Transformer 91.3 F1 WSJ-only vs BerkeleyParser 90.4; RNN seq2seq had not attained SOTA in small-data regimes |
| S9.11 | They deleted the recurrence, let every word attend to every other, quality and speed followed | generalisation | correct | Summary consistent with F6, F7, F20 and Table 2; catchphrase 'and so on, and so forth' preserved |

</details>

## Plan checks

*Computed from the plan and the brief, without an LLM.*

- F6 is used in 3 segments between cold open and wrap-up (S4, S5, S6): is it said more than once?
- F10 is used in 2 segments between cold open and wrap-up (S4, S6): is it said more than once?
- F11 is used in 2 segments between cold open and wrap-up (S4, S6): is it said more than once?
- F13 is used in 2 segments between cold open and wrap-up (S4, S5): is it said more than once?
- F16 is used in 2 segments between cold open and wrap-up (S4, S5): is it said more than once?
- F18 is used in 2 segments between cold open and wrap-up (S4, S5): is it said more than once?
- F19 is used in 2 segments between cold open and wrap-up (S4, S5): is it said more than once?
- F20 is used in 3 segments between cold open and wrap-up (S4, S6, S8): is it said more than once?
- F24 is used in 2 segments between cold open and wrap-up (S7, S8): is it said more than once?
- F27 is used in 2 segments between cold open and wrap-up (S7, S8): is it said more than once?
- F30 is used in 2 segments between cold open and wrap-up (S7, S8): is it said more than once?
- S4 has 12 numbers in its key points (1, 10000, 16, 2, 2048, 27, 4, 512, 6, 64, 73, 8); by ear, about three per segment is the limit. The plan speaks only: eight and four; sixteen; about seventy-three percent.
- S5 has 10 numbers in its key points (1, 16, 2, 25.7, 25.8, 27, 64, 73, 8, 98); by ear, about three per segment is the limit. The plan speaks only: ninety-eight percent; twenty-five point seven against twenty-five point eight.
- S7 has 22 numbers in its key points (0.9, 1, 1.8, 100, 12, 18, 19, 2, 2.0, 20, 2014, 26.30, 26.36, 27.3, 28.4, 3.3, 3.5, 40, 41.0, 41.8, 7.7, 91.3); by ear, about three per segment is the limit. The plan speaks only: twenty-eight point four BLEU; more than two BLEU; about twenty-three times the compute.
- S3 (150 words) has no planned moment: is it a dry stretch?
- S5 (260 words) has no planned moment: is it a dry stretch?

## Questions for the owner

1. One thing to remember: *The Transformer drops recurrence and lets every word attend to every other directly, winning on quality in a fraction of the training time.* Is that the paper's key message, in words a listener could repeat?
2. The key idea gets S4, S5, S6 (1010 words). Is the mechanism explained once, by the clearest route, and does it say *why* it works?
3. Prediction (S7: Setup by Theo, question put to Nora and the listener: before the number, how much better than the previous best ensemble do you expect — a few tenths of a BLEU point, one point, or two? Nora guesses small. Reveal: more than 2.0 BLEU, to 28.4 — the gut answer is wrong by a factor of several, which is why the margin is worth hearing.). Can a listener guess this by gut feeling, and is the answer a surprise?
4. Analogy (S4: Search engine analogy, placed before any jargon: query = the word being processed asking a question, keys = labels on every word, values = their contents, output = the relevance-weighted sum of values (search term, page titles, page contents, blended answer).). Breaks (S4: Said out loud in the same breath: a search engine returns discrete keyword-matched pages, but attention averages ALL values with learned, differentiable weights — no discrete result list, no string overlap. That mismatch is the instructive break: anyone trusting the analogy past it would expect hard retrieval, and the method is a soft blend.). Does the break teach something about the method?
5. Mini example (S4: Worked example with ear-followable arithmetic: two keys with dot products 8 and 4, key dimension 16, divide by 4, scaled scores 2 and 1, softmax about 73/27, output is that blend of the two values. The listener is to notice in the result that the arithmetic produced a soft blend and that the scaling kept the scores in the softmax's sensitive region — the mechanism standing in the numbers, not a recital of the paper's tables.). Can you follow it by ear, and does it show the mechanism?
6. Disagreement: *Is the headline translation win robust or a single-test-set fluke? Theo argues one WMT 2014 test set with no variance reported could be a lucky draw; Nora argues the margin is more than 2.0 BLEU over ensembles and the base model wins at about a twenty-third of the compute, so the claim stands even if the test set was lucky.* Could a fair reader land on either side?
7. Light moments (S1: Theo's dry 'Heh' at the hype around attention, and a playful jab that 2014 called and wants its mechanism back — teasing about the framing, never about the explanation or either host's knowledge.; S6: Theo's quip on the anaphora sentence: the classic hard case — even his cat resolves this 'it'. Keeps the concrete case playful without touching the mechanism or the explanation.; S7: The paper reports English-to-French as 41.8 in the abstract and Table 2 but 41.0 in the Section 6.1 text — even the authors could not pick one number; Theo deadpans that the listener can take their pick.). Are they factually right, and do they come from the content?
8. Title: *Attention Is All You Need*. Would you click on it?

## Questions on the script

*On the final, step 5 script. Each question quotes the place it asks about; the whole script is below.*

1. **The one thing to remember:** *The Transformer drops recurrence and lets every word attend to every other directly, winning on quality in a fraction of the training time.* Restated in nowhere in these words. It belongs in four places only: hinted in the cold open, worked out in the key idea, the interim summary, and once more in the wrap-up in different words. Is it anywhere else?

2. **Cold open** (69 words, type *Theo's skepticism*). Does it make you curious without giving the answer away?

   > **Theo** (S1.1): Attention has been bolted onto recurrent translators since twenty fourteen, so the word itself is not what is new. Heh, twenty fourteen called and wants its mechanism back.

   > **Nora** (S1.2): The paper's claim is a transduction model with no recurrence and no convolution at all, built solely on attention.

   > **Theo** (S1.3): How does a model whose encoder never reads in order know what comes next, and why would that be faster to train?

3. **Greeting.** Does it introduce the paper by ear: what it is about, the first author and colleagues, the year?

   > **Nora** (S2.1): And so on and so forth, with Nora and Theo. We are reading Attention Is All You Need by Ashish Vaswani and colleagues, twenty seventeen, on dropping recurrence from translation models entirely.

4. **Prediction** (S7: Setup by Theo, question put to Nora and the listener: before the number, how much better than the previous best ensemble do you expect — a few tenths of a BLEU point, one point, or two? Nora guesses small. Reveal: more than 2.0 BLEU, to 28.4 — the gut answer is wrong by a factor of several, which is why the margin is worth hearing.). Does a host commit to a guess in their own words before the reveal? The fact check rewrote S7.1 in that segment, and a correction patches one turn without seeing the moment, so check this one first.

5. **Analogy breaks** (S4: Said out loud in the same breath: a search engine returns discrete keyword-matched pages, but attention averages ALL values with learned, differentiable weights — no discrete result list, no string overlap. That mismatch is the instructive break: anyone trusting the analogy past it would expect hard retrieval, and the method is a soft blend.). Does the break still teach something about the method?

6. **Mini example** (S4: Worked example with ear-followable arithmetic: two keys with dot products 8 and 4, key dimension 16, divide by 4, scaled scores 2 and 1, softmax about 73/27, output is that blend of the two values. The listener is to notice in the result that the arithmetic produced a soft blend and that the scaling kept the scores in the softmax's sensitive region — the mechanism standing in the numbers, not a recital of the paper's tables.). Can you follow the arithmetic by ear, and does it hold against the best alternative rather than a straw man?

7. **Interim summary** (S8: Right after the results segment, before the practical meaning: where we are — a recurrence-free model connects every word to every other in one step; it beat every ensemble on translation at roughly a twenty-third of the compute and parses English without task-specific tuning. Then the segment moves to what that changes.). Does it come after the hardest part, and would it catch up a listener who drifted off?

8. **Disagreement:** *Is the headline translation win robust or a single-test-set fluke? Theo argues one WMT 2014 test set with no variance reported could be a lucky draw; Nora argues the margin is more than 2.0 BLEU over ensembles and the base model wins at about a twenty-third of the compute, so the claim stands even if the test set was lucky.* In the script, is it argued on both sides, or does one host give in after a turn?

9. **Two voices.** These are each host's longest turn. With the names removed, could you tell who is speaking?

   > **Nora** (S3.3): So the ingredients were all there, attention for dependencies regardless of distance, convolutions for parallelism, but nobody had assembled them into a model built on attention alone. The paper asks, can you connect any two positions in a constant number of operations and train fully in parallel, with nothing else?

   > **Theo** (S3.2): Heh, so attention was the passenger, not the driver. The convolutional models went the other way, computing all hidden states in parallel, but the operations to relate two positions grew with their distance, linearly in ConvS2S, logarithmically in ByteNet.

10. **The fact check rewrote 4 turns** (S1.3, S3.1, S6.2, S7.1), each one on its own. Do they still answer what the turn before them asked?

11. **Sign-off** (Nora has it this episode). Is the catchphrase worked into the sentence rather than tacked on?

    > **Nora** (S9.11): Anyone training a translation system, that is who. The cold open is answered: they deleted the recurrence, let every word attend to every other, quality and speed followed, and so on, and so forth.

## Script (final, step 5)

2273 words, about 15.2 minutes (plan: 2255 words). Fact IDs after each turn are the facts it relies on (see the brief below). Turns marked *corrected* were changed by the fact check.

### S1 Didn't attention already exist? (cold_open, lead Theo, 69 of 68 words, kept as drafted)

**Theo:** Attention has been bolted onto recurrent translators since twenty fourteen, so the word itself is not what is new. Heh, twenty fourteen called and wants its mechanism back.

**Nora:** The paper's claim is a transduction model with no recurrence and no convolution at all, built solely on attention. <sub>F1</sub>

**Theo:** How does a model whose encoder never reads in order know what comes next, and why would that be faster to train? <sub>F6, F11</sub> <sub>*corrected*</sub>

### S2 The one-token-at-a-time tax (problem, lead Nora, 156 of 150 words)

**Nora:** And so on and so forth, with Nora and Theo. We are reading Attention Is All You Need by Ashish Vaswani and colleagues, twenty seventeen, on dropping recurrence from translation models entirely.

**Nora:** Recurrent models pay a one-token-at-a-time tax: each position has to wait for the one before it, so within a single training example nothing can be parallelized. <sub>F5</sub>

**Theo:** You could still batch many examples together and let the GPU chew through them, right?

**Nora:** Memory caps how many examples fit in a batch, and at longer sequence lengths that sequential chain becomes the critical path while the GPUs sit idle waiting on it. <sub>F5</sub>

**Nora:** The thing to hold onto is this: the model that wins never reads the sentence in order, every word just looks at every other word, and that is what makes it fast and better. <sub>F6, F7</sub>

**Theo:** Heh, so the whole trick is deleting that chain, but what would it take to remove the sequential part entirely?

### S3 The pieces existed, unassembled (problem, lead Theo, 145 of 150 words, kept as drafted)

**Nora:** Attention itself is not the novelty, it has been riding inside recurrent translators for years, aligning source and target words regardless of how far apart they sit in the sentence, but in nearly every one of those systems it sat alongside the recurrence, not instead of it. <sub>F7</sub> <sub>*corrected*</sub>

**Theo:** Heh, so attention was the passenger, not the driver. The convolutional models went the other way, computing all hidden states in parallel, but the operations to relate two positions grew with their distance, linearly in ConvS2S, logarithmically in ByteNet.

**Nora:** So the ingredients were all there, attention for dependencies regardless of distance, convolutions for parallelism, but nobody had assembled them into a model built on attention alone. The paper asks, can you connect any two positions in a constant number of operations and train fully in parallel, with nothing else?

**Theo:** What would such a model have to look like?

### S4 Every word looks at every word (key_idea, lead Nora, 626 of 550 words)

**Nora:** Here is what it has to look like. Picture attention as a search engine: the query is the word being processed, the keys are labels on every word, the values are their contents. <sub>F12</sub>

**Theo:** A search engine returns a short list of matched pages, not a blend of everything. <sub>F12</sub>

**Nora:** That is where the analogy breaks, and the break is instructive: attention averages all the values with learned, differentiable weights, no result list, no string matching. <sub>F12, F14</sub>

**Theo:** So trusting it past that point gets the method wrong? <sub>F12, F14</sub>

**Nora:** Exactly, you would expect hard retrieval; the method is a soft blend, the output a weighted sum of the values. <sub>F12</sub>

**Theo:** Then word order has to come from somewhere else; without the chain, a bag of words.

**Nora:** Right, deleting the recurrence deletes what carried order, so the authors inject it separately: fixed sinusoidal positional encodings added to the input embeddings, wavelengths in a geometric progression. <sub>F18</sub>

**Theo:** Why does that give relative position? <sub>F19</sub>

**Nora:** Because the encoding at any fixed offset is a linear function of the base encoding, so the model can learn to attend by relative position. <sub>F19</sub>

**Theo:** How are the weights computed? <sub>F12</sub>

**Nora:** The core is scaled dot-product attention: dot products of the query with all keys, each divided by the square root of the key dimension, then a softmax into weights, and a weighted sum of the values. <sub>F12</sub>

**Theo:** That division by the square root is the part I want justified. <sub>F13</sub>

**Nora:** The scaling is load-bearing: dot products grow with the key dimension, large scores push the softmax into a saturated region with tiny gradients, so learning stalls. <sub>F13</sub>

**Theo:** Give me tiny numbers, I want to see the arithmetic. <sub>F12, F13</sub>

**Nora:** Take a pair of keys, with dot products eight and four. <sub>F12, F13</sub>

**Theo:** Key dimension sixteen? <sub>F12, F13</sub>

**Nora:** So we divide by four. <sub>F12, F13</sub>

**Theo:** The scaled scores are two and one. <sub>F12, F13</sub>

**Nora:** Exactly, the softmax gives about seventy-three percent and twenty-seven percent, so the output is that blend of the values. <sub>F12, F13</sub>

**Theo:** Heh, so even a clear favorite keeps a soft slice, not a hard zero. <sub>F12, F13</sub>

**Nora:** Right, and notice in the result: the arithmetic produced a soft blend, and the scaling kept the scores where the softmax stays sensitive. <sub>F13</sub>

**Theo:** But if every output averages all the values, the whole sentence gets smeared together, grammar and meaning indistinguishable. <sub>F6</sub>

**Nora:** That smearing is what a single head suffers, it costs resolution. So the authors run several heads in parallel, each on its own learned projection. <sub>F6, F14, F16</sub>

**Theo:** Then concatenate and re-project? <sub>F14</sub>

**Nora:** Yes, jointly attending to different representation subspaces at different positions. <sub>F16</sub>

**Theo:** Surely running several heads in parallel costs more compute. <sub>F15</sub>

**Nora:** No, each head works in a reduced dimension, so the total lands about the same as a full-width head, eight heads of sixty-four dimensions each here. <sub>F15</sub>

**Theo:** Okay, the whole model around that, then. <sub>F8</sub>

**Nora:** The encoder is a stack of six identical layers, each with multi-head self-attention then a feed-forward network, all in a five-hundred-twelve-dimensional space, with residual connections and layer normalization around each sub-layer. <sub>F8, F9, F17</sub>

**Theo:** And the decoder? <sub>F10</sub>

**Nora:** Six layers too, adding masked self-attention, each position attends only to earlier outputs, plus a sub-layer attending over the encoder output. <sub>F10, F11</sub>

**Theo:** So what did deleting the chain buy? <sub>F6, F20</sub>

**Nora:** Any two positions are now connected in a constant number of operations, with constant path length and constant sequential steps, so a whole layer runs in parallel. <sub>F6, F20</sub>

**Theo:** And per layer, against recurrence? <sub>F21</sub>

**Nora:** Both, in the usual case: sentences are shorter than the representation dimension, and there each self-attention layer comes out cheaper than a recurrent layer. <sub>F21</sub>

**Theo:** So the claim on the table is the first transduction model built entirely on self-attention. <sub>F7</sub>

**Nora:** Exactly, every word attends to every other directly, no recurrent layers, no convolutions, order injected by the positional encodings, that is the whole architecture. <sub>F1, F7</sub>

**Theo:** Fine, but does it survive being poked? Delete the encodings, drop the scaling, use a single head. What breaks first?

### S5 What breaks if you touch it (key_idea, lead Theo, 248 of 260 words)

**Nora:** Delete the positional encodings and the model becomes a bag of words, every position interchangeable, order gone entirely. <sub>F18</sub>

**Theo:** So where does word order come from instead, if not from the chain? <sub>F18, F19</sub>

**Nora:** From that sinusoidal encoding we built in, added to the embeddings; because the encoding at any fixed offset is a linear function of the base, the model can learn to attend by relative position. <sub>F18, F19</sub>

**Theo:** Second poke: is the square root scaling just cosmetic? Remove it entirely, with raw dot products of sixteen and eight. <sub>F13</sub>

**Nora:** Unscaled, the softmax saturates, putting over ninety-nine point nine percent on the first key, gradients vanishing, so learning stalls. <sub>F13</sub>

**Theo:** And if you do keep the scaling, what happens to those same scores? <sub>F13</sub>

**Nora:** They shrink to a manageable size, giving the same soft blend we computed in the build, staying in the softmax's sensitive region where gradients stay healthy. <sub>F13</sub>

**Theo:** Third poke: why run multiple heads instead of one? Didn't the averaging problem from the build make that necessary? <sub>F6, F16</sub>

**Nora:** A single head averages the attention-weighted positions and loses resolution, the smearing we identified. The authors measured it: one head loses nearly a full BLEU point on the dev set. <sub>F6, F16, F32</sub>

**Theo:** And didn't everyone assume positions had to be learned parameters rather than fixed? <sub>F37</sub>

**Nora:** The authors ran exactly that variation: fixed sinusoids against learned embeddings, twenty-five point seven against twenty-five point eight BLEU, nearly identical, the fixed encoding earns its keep. <sub>F37</sub>

**Theo:** So the mechanism survives all three pokes. Now let's watch it work on one real sentence.

### S6 One sentence, watched closely (key_idea, lead Nora, 199 of 200 words)

**Nora:** Take one concrete sentence: The animal didn't cross the street because it was too tired. The encoder reads the whole thing at once, every position attending to every other in a single step. <sub>F6, F20</sub>

**Theo:** Heh, where a recurrent chain would need eleven sequential steps just to carry the signal from the first word to the last. And even my cat resolves which it we mean. <sub>F20</sub> <sub>*corrected*</sub>

**Nora:** The decoder still writes left to right under the masked self-attention we built, but its encoder-decoder attention lets each new word look at every source position at once. <sub>F10, F11</sub>

**Theo:** So generation stays sequential, but the looking back is fully parallel. <sub>F10, F11</sub>

**Nora:** Now the hard case: at it, the model must link back to animal across the whole middle of the sentence. That constant-path connection from the build says distance no longer costs extra steps. <sub>F6, F20</sub>

**Theo:** So the prediction is that long-range links stay learnable with no degradation over distance, and some heads should specialize in exactly those links. Did the authors ever look inside? <sub>F6, F20</sub>

**Nora:** They did, in the appendix: the attention visualizations show individual heads specializing, a head linking the verb making to more difficult across a sentence, others tracking its back to its antecedent. <sub>F39</sub>

**Theo:** Does it hold?

### S7 The verdict, then the fine print (does_it_work, lead Theo, 354 of 382 words)

**Nora:** The verdict first: on the paper's own terms, yes, it works, and the cost comparison is fair, because they report quality and training compute side by side for the leading competitors on both language pairs. <sub>F27, F30</sub> <sub>*corrected*</sub>

**Theo:** Before I believe the headline, how much better than the previous best ensemble do you expect it to be, a nudge, a real jump, or a chasm?

**Nora:** Honestly, I would guess small, a nudge, maybe half a point at most, nothing dramatic, because these leaderboard jumps between competing systems are usually tiny and often within noise on these benchmarks.

**Theo:** The big model scores twenty-eight point four BLEU on English-to-German, more than two BLEU above the best previously reported models, ensembles included. <sub>F2, F27</sub>

**Nora:** That margin is a chasm in translation, not the usual nudge you see between competing systems on a leaderboard, where even a few tenths of a point is already news. <sub>F27</sub>

**Theo:** On English-to-French it sets a new single-model record, though the abstract says forty-one point eight and the results text says forty-one, so take your pick. <sub>F3, F28, F29</sub>

**Nora:** And the cost side is stark: the base model beats every published model and ensemble, while the best convolutional ensemble needed about twenty-three times the compute to land on a worse score. <sub>F24, F30, F31</sub>

**Theo:** One single test set, no variance reported anywhere in the paper, so the whole margin could be a lucky draw on that particular set. <sub>F27</sub>

**Nora:** No, no, but listen, even if that test set was lucky, the base model still wins at a fraction of the compute, and a gap of more than two BLEU over ensembles is hard to call noise. <sub>F27, F30, F31</sub>

**Theo:** And the base model got there in about twelve hours on a small cluster of GPUs, which is the part that changes the economics of running these experiments, not weeks on a big farm. <sub>F24</sub>

**Nora:** The fine print in the model variations: shrinking the key dimension hurts too, beyond that single-head cost from the stress test, so the attention choices are load-bearing. <sub>F33</sub>

**Theo:** And on English constituency parsing with only about forty thousand training sentences it beats the BerkeleyParser where recurrent sequence models had failed. So what does that change for you? <sub>F35, F36</sub>

### S8 What changes on Monday (so_what, lead Nora, 255 of 270 words)

**Nora:** Where we landed: no recurrence, every word attends to every other in one step, beating all ensembles on translation at a fraction of the compute, and parsing English without task-specific tuning on small data. <sub>F6, F7, F20, F27, F30, F35, F36</sub>

**Theo:** So what changes in practice on Monday morning for you then?

**Nora:** The training timeline collapses. The base model trains in about twelve hours on a small cluster of GPUs, and the big one in three and a half days, so you iterate on architecture instead of waiting. <sub>F24, F34</sub>

**Theo:** Heh, so the bottleneck moves from the GPU queue to your coffee supply, and you get to try a few architectures before lunch.

**Nora:** And for actually using these systems, quality per unit compute jumps by an order of magnitude, since a single model now beats the ensembles that used to define the state of the art in translation. <sub>F27, F30</sub>

**Theo:** But what are the limits of the thing itself when you really push it?

**Nora:** The price of that constant-path design is quadratic cost in sequence length, so very long documents get expensive; the authors suggest restricting each position to a local neighborhood as the fix. <sub>F20</sub>

**Theo:** And the evaluation covers text only, translation and parsing, with images, audio and video left as future work; generation is still sequential, one token at a time. <sub>F4</sub>

**Nora:** So the practical default shifts: reach for attention-based encoder-decoder stacks, train bigger models cheaply, the big configuration has hundreds of millions of parameters and still took only days, and the authors released the training code. <sub>F34, F38</sub>

**Theo:** But what stays when all the numbers finally fade?

### S9 What stays (wrap_up, lead Nora, 221 of 225 words)

**Nora:** Back to your opening, Theo: attention was already bolted onto recurrent translators since twenty fourteen, so the authors' move was not inventing attention but simply deleting the recurrence around it, nothing more. <sub>F1, F7</sub>

**Theo:** Heh, so the whole paper is an exercise in subtraction, removing the sequential chain rather than adding some new clever part to the old design.

**Nora:** And the reported numbers say that this deletion alone was enough to take the state of the art on translation, beating every previous model and ensemble in their comparison table. <sub>F27, F30</sub>

**Theo:** Then what stays, in your words, when the numbers fade?

**Nora:** What stays is this: they stopped reading sentences in order, every word just looks at every other word directly, and that single change made translation better and dramatically cheaper to train. <sub>F6, F18, F20</sub>

**Theo:** Compress the evidence into one line for me.

**Nora:** Twenty-eight point four BLEU on English-to-German, more than two points over the best ensembles at a fraction of their compute. <sub>F27, F30</sub>

**Theo:** And the parsing result?

**Nora:** On English parsing with small training data, ninety-one point three F one, beating systems that recurrent models could not match. <sub>F35, F36</sub>

**Theo:** Who would actually use this on Monday?

**Nora:** Anyone training a translation system, that is who. The cold open is answered: they deleted the recurrence, let every word attend to every other, quality and speed followed, and so on, and so forth. <sub>F6, F7, F20</sub>

## Editor's notes (step 4)

*The editor's notes on the draft, the basis of its rewrite.*

The draft lands the planned moments — the search-engine analogy with its break, the worked softmax arithmetic, the prediction-and-reveal, the two-sided disagreement, the 41.8-versus-41.0 joke, the cat quip, the 'exercise in subtraction' close and the catchphrase ending — and all four planned one-thing statements are present (S2.5 hint, S4.25 worked out, S8.1 summary, S9.4 fresh words). The main problems are repetition (F6 appears in five segments; F13, F16, F18, F19, F20, F24, F27, F30, F35, F36 each in two or more), pet-phrase misuse ('Compared to what?' three times, 'No, no, but listen.' where nothing is contradicted, 'Who would actually use this on Monday?' self-answered), a question run in S4.21-S4.24, a one-word start in S4.12, self-setup turns in S8.2-S8.3, a 69/31 talk share skewed to Nora, and three segments outside their word ranges (S4 one over, S5 and S6 one and four under). One arithmetic fix is needed: the plan's S5 perturbation (dot products 16 and 8, key dimension 64) gives an unscaled softmax of about 99.97/0.03, not 98/2 — 98/2 belongs to 8 and 4 with dimension 16, which is S4's mini example, so S5 must use 16 and 8 with dimension 64, say 'over ninety-nine point nine percent' unscaled, and refer back to S4's scaled 73/27. Spelled-out years (twenty fourteen, twenty seventeen) are required by the style rule and are not content numbers.

### S1 (keep)

- **Keep:** S1.1 Theo's skeptic fact plus the 'twenty fourteen called and wants its mechanism back' light moment
- **Keep:** S1.2 Nora's statement of the actual claim (F1)
- **Keep:** S1.3 Theo's closing question left hanging as the episode's puzzle
- **Keep:** The spelled-out year twenty fourteen is correct style; no content numbers in this segment

### S2 (rewrite)

- **Add:** Within range (165 of 135-172); no addition needed
- **Restyle:** S2.4: remove the pet phrase 'No, no, but listen' — nothing is being contradicted here, Nora is elaborating; reserve that phrase for her counter in the S7 disagreement. Start plainly: 'Memory caps how many examples fit in a batch...'
- **Keep:** S2.1 the greeting with the show name after the jingle, plus the episode intro
- **Keep:** S2.2-S2.4 the two halves of F5 (sequential chain; memory-capped batching)
- **Keep:** S2.5 the one-thing hint — one of the four planned statements, keep in substance
- **Keep:** S2.6 Theo's closing question handing to S3

### S3 (keep)

- **Keep:** S3.2 'attention was the passenger, not the driver' and the ConvS2S/ByteNet linear-versus-logarithmic contrast
- **Keep:** S3.3 the open question: constant operations plus full parallel with nothing else
- **Keep:** S3.4 Theo's 'What would such a model have to look like?' transition
- **Keep:** Saying 'for years' instead of repeating the year is right — S1 already said twenty fourteen

### S4 (rewrite)

- **Cut:** S4.6 'The analogy still leaves the scoring itself unexplained' — meta filler; go straight from the analogy break to Theo's word-order objection
- **Cut:** S4.23-S4.24: cut both turns — 'Compared to what?' is a pet phrase allowed at most once in the episode, and Nora's answer repeats F21 already inside S4.22; fold 'sentences are usually shorter than the representation dimension, so each layer comes out faster too' into S4.22. This also ends the question run S4.21-S4.24
- **Cut:** S4.14: trim to the single 'notice in the result' sentence; the scaling rationale was already given in S4.8
- **Cut:** S4.15-S4.16: state the smearing/resolution caveat (F6) once here as the problem multi-head solves; S5 and S6 must refer back to this, not restate
- **Add:** S4 is 633 words, one over the 632 maximum; the cuts above bring it inside the 495-632 range with substance intact
- **Add:** Split Nora's long turns (S4.5, S4.22, S4.25) to at most about thirty-five words each and let Theo react between them — this also rebalances the episode's 69/31 talk share toward Theo
- **Restyle:** S4.12: 'Exactly.' is a one-word sentence with a full stop; rewrite as 'Exactly, the softmax of two and one gives about seventy-three percent and twenty-seven percent...'
- **Restyle:** S4.21-S4.22 is the why-it-works payoff (constant operations, constant path length, full parallelism, F6/F20/F21) — keep it here as the single best place for F6 and F20; later segments refer back
- **Keep:** S4.1-S4.3 the search-engine analogy and its break said in the same breath — the planned analogy moment
- **Keep:** S4.4 Theo's bag-of-words objection
- **Keep:** S4.5 sinusoidal positional encodings (F18/F19) — best place; S5 refers back
- **Keep:** S4.7-S4.13 the scaled dot-product build and the mini example (eight and four, sixteen, two and one, about seventy-three twenty-seven) — arithmetic verified: softmax of 2 and 1 is 73/27
- **Keep:** S4.13 Theo's 'even a two-to-one gap gives a soft twenty-seven percent' — light moment from the content
- **Keep:** S4.15-S4.18 the multi-head fix and the compute answer (F6/F14/F15/F16)
- **Keep:** S4.19-S4.20 the full encoder/decoder structure (F8/F10/F11/F17) — S6 refers back to the masking
- **Keep:** S4.25 the claim and the worked-out one thing (F1/F7) — second of the four planned statements
- **Keep:** S4.26 Theo's poke transition into S5

### S5 (rewrite)

- **Cut:** S5.2-S5.3 re-explain F18/F19 from S4.5; cut and refer back ('that encoding we added in the build')
- **Cut:** S5.5-S5.10 redo S4's mini example with identical numbers (eight and four, sixteen); replace with the distinct perturbation described under add
- **Cut:** S5.11-S5.13 re-explain F6/F16 from S4.15-S4.16; refer back instead
- **Add:** S5 is 233 words, one under the 234 minimum; add thirty to sixty words of substance: (a) the corrected perturbation — key dimension sixty-four, raw dot products sixteen and eight; unscaled, softmax(16,8) is about ninety-nine point nine seven percent on the first key (the plan's 'ninety-eight percent' is arithmetically wrong for 16 and 8; 98/2 belongs to 8 and 4 with dimension 16, which is S4's example), saturated with vanishing gradients; scaled by eight the scores become two and one — refer back to S4's seventy-three twenty-seven blend rather than recomputing it; (b) evidence for the third poke: single-head attention costs nearly a full BLEU point on the dev set (F32, twenty-four point nine against twenty-five point eight) — say it in words if the number budget runs tight
- **Restyle:** S5.1: the lead is Theo, so have Theo open with the first poke ('Delete the positional encodings — what happens?') and Nora answer, instead of Nora opening cold
- **Restyle:** Numbers by ear: at roughly 260 words the segment allows about five numbers; the planned ones are the unscaled saturation share and twenty-five point seven against twenty-five point eight; keep the scaled two-and-one as a reference back to S4, not a recomputation
- **Keep:** S5.14-S5.16 the learned-versus-sinusoidal surprise (F37): twenty-five point seven against twenty-five point eight BLEU — the fixed encoding earns its keep
- **Keep:** S5.17 Theo's 'the mechanism survives all three pokes' transition to S6

### S6 (rewrite)

- **Cut:** S6.1 and S6.5-S6.7 restate F6/F20 from S4.21-S4.22; refer back ('that constant-path-length connection from the build') instead of restating
- **Add:** S6 is 176 words, under the 180 minimum; add the paper's own confirmation of the prediction — the appendix attention visualizations (F39): individual heads specialize, one links the verb 'making' to 'more difficult' across a sentence, others track 'its' back to its antecedent. This answers the prediction with the authors' evidence and fills the segment (about forty words)
- **Restyle:** S6.3-S6.4 re-explain the decoder masking (F10/F11) from S4.20; compress to one clause referring back to the masked self-attention we built
- **Keep:** S6.1 the concrete sentence 'The animal didn't cross the street because it was too tired'
- **Keep:** S6.2 Theo's 'nine sequential steps' arithmetic (ten words, first to last) and the cat quip — the planned light moment
- **Keep:** S6.8 Theo's 'Does it hold?' hand to S7

### S7 (rewrite)

- **Cut:** S7.11 Nora's 'quiet revolution' turn repeats S7.7's base-model point (F30) — cut it
- **Cut:** S7.2's option list 'one point, or a full two' adds unplanned numbers; rephrase without digits: 'a nudge, a real jump, or a chasm?'
- **Add:** S7.6 should say the actual discrepancy — forty-one point eight in the abstract and table, forty-one in the results text (F28/F29); that is the joke. Keep the segment's numbers to about eight (390 words allows roughly that)
- **Restyle:** S7.1: the lead is Theo and the prediction needs Theo to ask first; have Theo open with the verdict question and the prediction, Nora guesses small, then the reveal
- **Restyle:** S7.8: drop 'Compared to what?' — the pet phrase may appear at most once in the episode; make the objection concrete instead: 'One test set, no variance reported anywhere in the paper, so the margin could be a lucky draw on that set.' Keep the disagreement two-sided: Theo's test-set objection (S7.8) answered by Nora's margin-plus-cost argument (S7.9), and give Nora the reserved 'No, no, but listen.' as her counter there
- **Restyle:** S7.12: F32 (single-head cost) now lives in S5; here refer back in a few words ('that single-head cost from the stress test') and keep F33 (shrinking the key dimension hurts)
- **Keep:** S7.3-S7.5 the prediction and reveal — Nora guesses small, the reveal is twenty-eight point four BLEU, more than two BLEU over the ensembles (F2/F27)
- **Keep:** S7.6 the forty-one point eight versus forty-one light moment (F3/F28/F29/F24)
- **Keep:** S7.7 the cost comparison — base model beats everything at about a twenty-third of the ConvS2S ensemble's compute (F24/F30/F31; 7.7e19 over 3.3e18 is 23.3)
- **Keep:** S7.8-S7.9 the planned disagreement argued on both sides with the paper's numbers
- **Keep:** S7.13 the parsing generalization (F35/F36) — best place; S8 refers back
- **Keep:** S7.14 Theo's 'So what does that change for you?'

### S8 (rewrite)

- **Cut:** S8.10's opening sentence restates the S8.1 interim summary (F24/F27/F30/F20/F4); cut the restatement and keep only the closing question 'But what stays when the numbers fade?'
- **Add:** Fix the self-setup: S8.2 Nora states the parsing generalization (referring back to S7.13), S8.3 Theo asks 'So what changes in practice?', S8.4 Nora answers with the training-timeline collapse (F24/F34) — the question must belong to Theo, the answer to Nora
- **Restyle:** S8.6: drop 'Compared to what?'; Theo asks plainly 'But what are the limits of the thing itself when you push it?' and Nora answers in S8.7-S8.8
- **Restyle:** S8.7: frame the quadratic cost as the price of the constant-path-length design from the build — refer back to F20 rather than restating the table row
- **Keep:** S8.1 the interim summary — third of the four planned one-thing statements
- **Keep:** S8.4 Theo's coffee-supply light moment
- **Keep:** S8.7-S8.8 the stated limits: quadratic cost for very long sequences with the neighborhood-of-size-r fix, text-only evaluation, still-sequential generation (F20/F4)
- **Keep:** S8.9 the practical default: attention-based encoder-decoder stacks, big models cheaply, code released (F34/F38)

### S9 (rewrite)

- **Restyle:** S9.7: Theo asks 'Who would actually use this on Monday?' and answers it himself in the same turn; split so Nora answers in S9.8 — which also gives Nora the final turn with the catchphrase
- **Restyle:** Optional: have Nora open the wrap-up (segment lead) with the callback to Theo's opening
- **Keep:** S9.1-S9.2 the cold-open callback: attention existed in twenty fourteen, the move was deleting the recurrence (F1/F7/F27)
- **Keep:** S9.3 Theo's 'exercise in subtraction' line
- **Keep:** S9.4 the one thing in fresh words — the fourth and final planned statement
- **Keep:** S9.5-S9.6 the evidence in one line (F27/F30/F35)
- **Keep:** S9.8 Nora's final turn ending with 'and so on, and so forth' worked into the last sentence — the single catchphrase occurrence; the show name in the S2.1 greeting is the other allowed occurrence

## Draft (dialogue, step 3)

<details><summary>The draft before the editor: 2290 words</summary>

### S1 Didn't attention already exist? (cold_open, lead Theo, 68 of 68 words)

**Theo:** Attention has been bolted onto recurrent translators since twenty fourteen, so the word itself is not what is new. Heh, twenty fourteen called and wants its mechanism back.

**Nora:** The paper's claim is a transduction model with no recurrence and no convolution at all, built solely on attention. <sub>F1</sub>

**Theo:** How does a model that never reads in order know what comes next, and why would that be faster to train?

### S2 The one-token-at-a-time tax (problem, lead Nora, 165 of 150 words)

**Nora:** And so on and so forth, with Nora and Theo. Today we are reading Attention Is All You Need by Ashish Vaswani and colleagues, twenty seventeen, the paper that asks whether a translation model can drop recurrence entirely.

**Nora:** Recurrent models pay a one-token-at-a-time tax: to compute position i the network must first finish position i minus one, so within one training example nothing can be parallelized. <sub>F5</sub>

**Theo:** You could still batch many examples together and let the GPU chew through them, right?

**Nora:** No, no, but listen, memory caps how many examples fit in a batch, and at longer sequence lengths that sequential chain becomes the critical path while the GPUs sit idle. <sub>F5</sub>

**Nora:** The thing to hold onto is this: the model that wins never reads the sentence in order, every word just looks at every other word, and that is what makes it fast and better. <sub>F6, F7</sub>

**Theo:** Heh, so the whole trick is deleting that chain, but what would it take to remove the sequential part entirely?

### S3 The pieces existed, unassembled (problem, lead Theo, 144 of 150 words)

**Nora:** Attention itself is not the novelty, it has been riding inside recurrent translators for years, aligning source and target words regardless of how far apart they sit in the sentence, but in every one of those systems it sat alongside the recurrence, never instead of it.

**Theo:** Heh, so attention was the passenger, not the driver. The convolutional models went the other way, computing all hidden states in parallel, but the operations to relate two positions grew with their distance, linearly in ConvS2S, logarithmically in ByteNet.

**Nora:** So the ingredients were all there, attention for dependencies regardless of distance, convolutions for parallelism, but nobody had assembled them into a model built on attention alone. The paper asks, can you connect any two positions in a constant number of operations and train fully in parallel, with nothing else?

**Theo:** What would such a model have to look like?

### S4 Every word looks at every word (key_idea, lead Nora, 633 of 550 words)

**Nora:** Here is what it has to look like. Picture attention as a search engine. The query is the word being processed, asking a question of the sentence; the keys are labels on every word, the values are their contents, and the output is the relevance-weighted sum of the values. <sub>F12</sub>

**Theo:** Hold on, a search engine returns a short list of matched pages, not a blend of everything. <sub>F12</sub>

**Nora:** That is where the analogy breaks, and the break is instructive. A search engine returns discrete keyword-matched pages; attention averages all the values with learned, differentiable weights, no result list, no string matching. Trust it past that point and you expect hard retrieval; the method is a soft blend. <sub>F12, F14</sub>

**Theo:** Then where does word order come from? Without the chain it is a bag of words.

**Nora:** Right, deleting the recurrence deletes the thing that carried order, so the authors inject order separately: fixed sinusoidal positional encodings added to the input embeddings, wavelengths in a geometric progression. The encoding at any fixed offset is a linear function of the base encoding, so the model can learn to attend by relative position. <sub>F18, F19</sub>

**Theo:** The analogy still leaves the scoring itself unexplained. <sub>F12</sub>

**Nora:** The core is scaled dot-product attention: dot product of the query with every key, each divided by the square root of the key dimension, softmax into weights, then the weighted sum of the values. <sub>F12</sub>

**Nora:** The scaling is load-bearing: dot products grow with the key dimension, and large scores push the softmax into a saturated region with tiny gradients, so learning stalls. Dividing keeps the scores where the softmax stays sensitive. <sub>F13</sub>

**Theo:** Give me tiny numbers, I want to see the arithmetic.

**Nora:** Say two keys. The query's dot product with the first is eight, with the second four, and the key dimension is sixteen. <sub>F12, F13</sub>

**Theo:** So you divide by four, and the scores become two and one? <sub>F12, F13</sub>

**Nora:** Exactly. The softmax of two and one gives about seventy-three percent and twenty-seven percent, so the output is that blend of the two values. <sub>F12, F13</sub>

**Theo:** Heh, so even a two-to-one gap gives a soft twenty-seven percent, not a hard zero. <sub>F12, F13</sub>

**Nora:** Right, and notice why the scaling mattered: large raw scores would have pushed the softmax to nearly all-or-nothing, gradients vanishing. Kept small, it stays sensitive and the blend stays soft. <sub>F13</sub>

**Theo:** But if every output averages all the values, the sentence gets smeared together, grammar and meaning indistinguishable. <sub>F6</sub>

**Nora:** That smearing is what a single head suffers, it costs resolution. So the authors run several heads in parallel, each on its own learned projection of queries, keys and values, then concatenate and re-project, jointly attending to different representation subspaces at different positions. <sub>F6, F14, F15, F16</sub>

**Theo:** Surely several heads in parallel cost more compute. <sub>F15</sub>

**Nora:** No, each head works in a reduced dimension, so the total lands about the same as one full-width head. <sub>F15</sub>

**Nora:** Now the full structure. The encoder is a stack of identical layers, each with multi-head self-attention then a position-wise feed-forward network, with residual connections and layer normalization around each sub-layer. <sub>F8, F17</sub>

**Nora:** The decoder stack adds masked self-attention, each position attends only to earlier outputs, plus a sub-layer attending over the encoder output. <sub>F10, F11</sub>

**Theo:** So what did deleting the chain buy? <sub>F6, F20</sub>

**Nora:** Any two positions are now connected in a constant number of operations, constant path length, constant sequential steps, so a whole layer runs in parallel. And since sentences are usually shorter than the representation dimension, each layer comes out faster too. <sub>F6, F20, F21</sub>

**Theo:** Compared to what? <sub>F21</sub>

**Nora:** The recurrent layers, when sequence length is below the representation dimension, the usual case for sentences. <sub>F21</sub>

**Nora:** So the claim on the table: the first transduction model built entirely on self-attention, every word attending to every other directly, no recurrent layers, no convolutions, order injected by the positional encodings. <sub>F1, F7</sub>

**Theo:** Fine, but does it survive being poked? Delete the encodings, drop the scaling, use a single head. What breaks first?

### S5 What breaks if you touch it (key_idea, lead Theo, 233 of 260 words)

**Nora:** Delete the positional encodings and the model becomes a bag of words, every position interchangeable, order gone. <sub>F18</sub>

**Nora:** The sinusoidal encoding is the piece that replaces the chain, injecting order back in. <sub>F18</sub>

**Nora:** Because the encoding at any fixed offset is a linear function of the base encoding, the model can learn to attend by relative position. <sub>F19</sub>

**Theo:** Second poke: is the square root scaling cosmetic? What if you remove it entirely? <sub>F13</sub>

**Nora:** Say the dot products are eight and four, with key dimension sixteen. <sub>F13</sub>

**Nora:** Unscaled, the softmax puts about ninety-eight percent on the first key, two percent on the second. <sub>F13</sub>

**Theo:** Saturated, gradients nearly zero, so learning stalls. <sub>F13</sub>

**Nora:** Now divide by the square root of the key dimension, four, and the scores become two and one. <sub>F13</sub>

**Nora:** The softmax turns that into a soft seventy-three twenty-seven blend, staying in its sensitive region. <sub>F13</sub>

**Nora:** The scaling is load-bearing, not decoration. <sub>F13</sub>

**Theo:** Third poke: why run multiple heads instead of one? <sub>F6, F16</sub>

**Nora:** A single head averages the attention-weighted positions and loses effective resolution. <sub>F6, F16</sub>

**Nora:** Multi-head runs several projections in parallel to attend to different subspaces at different positions. <sub>F16</sub>

**Theo:** And didn't everyone assume positions had to be learned parameters? <sub>F37</sub>

**Nora:** The authors ran the variation: fixed sinusoids against learned embeddings, twenty-five point seven against twenty-five point eight BLEU. <sub>F37</sub>

**Nora:** Nearly identical, which is the surprise, the fixed encoding earns its keep. <sub>F37</sub>

**Theo:** So the mechanism survives all three pokes. Now let's watch it work on one real sentence.

### S6 One sentence, watched closely (key_idea, lead Nora, 176 of 200 words)

**Nora:** Take one concrete sentence: The animal didn't cross the street because it was too tired. The encoder reads the whole thing at once, with every position attending to every other in a single step. <sub>F6, F20</sub>

**Theo:** Heh, where a recurrent chain would need nine sequential steps just to carry the signal from the first word all the way to the last. And even my cat resolves which it we mean. <sub>F6, F20</sub>

**Nora:** The decoder generates left to right, but its self-attention is masked so each position sees only earlier outputs, while the encoder-decoder attention lets every new word look at all source positions at once. <sub>F10, F11</sub>

**Theo:** So generation stays sequential, but the looking back is fully parallel. <sub>F10, F11</sub>

**Nora:** Now the hard case. At the word it, the model must link back to animal across the whole middle of the sentence. <sub>F6, F20</sub>

**Theo:** The mechanism predicts they connect regardless of distance. <sub>F6, F20</sub>

**Nora:** So long-range links should be learnable without the degradation recurrent models show over long spans, and if the mechanism is right, some attention heads should specialize in exactly those long-distance links. <sub>F6, F20</sub>

**Theo:** Does it hold?

### S7 The verdict, then the fine print (does_it_work, lead Theo, 390 of 382 words)

**Nora:** The verdict first: on the paper's own terms, yes, it works, and the cost comparison is fair, because they report both translation quality and total training FLOPs for every competitor they cite. <sub>F27, F30</sub>

**Theo:** Before I believe the headline, how much better than the previous best ensemble do you expect it to be, a few tenths of a BLEU point, one point, or a full two?

**Nora:** Honestly, I would guess small, a few tenths of a point, maybe half a point at most, nothing dramatic, because these leaderboard jumps are usually tiny.

**Theo:** The big model scores twenty-eight point four BLEU on English-to-German, more than two BLEU above the best previously reported models, ensembles included. <sub>F2, F27</sub>

**Nora:** That margin, more than two BLEU over the ensembles, is a chasm in translation, not the usual nudge you see between competing systems on a leaderboard. <sub>F27</sub>

**Theo:** Heh, on English-to-French it sets a new single-model record after a few days of training on several GPUs, though the abstract and the results text disagree on the exact score, so take your pick. <sub>F3, F28, F29, F24</sub>

**Nora:** And the cost side is stark: the base model beats every published model and ensemble, while the best convolutional ensemble needed about twenty-three times the compute to land on a worse score. <sub>F24, F30, F31</sub>

**Theo:** Compared to what? One test set, no variance reported anywhere in the paper, so the whole margin could be a lucky draw on that particular set. <sub>F27</sub>

**Nora:** But even if the test set was lucky, the base model still wins at a fraction of anyone's compute, and a gap of more than two BLEU over ensembles is hard to dismiss as noise. <sub>F27, F30, F31</sub>

**Theo:** And the base model got there in well under a day on a small cluster of GPUs, which is the part that changes the economics of running these experiments. <sub>F24</sub>

**Nora:** That base model alone already surpasses every previous single model and ensemble, at a tiny fraction of their training cost, which is the quiet revolution in the table. <sub>F30</sub>

**Theo:** The fine print on the design itself: a single attention head costs nearly a full BLEU point, and shrinking the key dimension hurts too, so those attention choices are load-bearing. <sub>F32, F33</sub>

**Nora:** And it generalizes beyond translation: on English constituency parsing with only a small training set of tens of thousands of sentences, it beats the BerkeleyParser where recurrent sequence models had failed. <sub>F35, F36</sub>

**Theo:** So what does that change for you?

### S8 What changes on Monday (so_what, lead Nora, 276 of 270 words)

**Nora:** Where we landed: a model with no recurrence, every word attending to every other in a single step, beating all the ensembles on translation at a fraction of the compute. <sub>F6, F7, F20, F27, F30</sub>

**Nora:** It also parses English without task-specific tuning, which the recurrent models could not do on small data. So what changes in practice? <sub>F35, F36</sub>

**Nora:** The training timeline collapses. The base model trains in about twelve hours on a small GPU cluster, and the big one in three and a half days, so you iterate on architecture instead of waiting. <sub>F24, F34</sub>

**Theo:** Heh, so the bottleneck moves from the GPU queue to your coffee supply, and you get to try a few architectures before lunch.

**Nora:** For using these systems, quality per unit compute jumps by an order of magnitude, since a single model now beats the ensembles that used to define the state of the art. <sub>F27, F30</sub>

**Theo:** Compared to what? The old ensembles, sure, but what are the limits of this thing itself when you push it?

**Nora:** The authors state them plainly: self-attention costs grow quadratically with sequence length, so very long documents get expensive, and they suggest restricting each position to a local neighborhood as the fix. <sub>F20</sub>

**Theo:** Evaluation covers text only, translation and parsing, with images, audio and video left as future work, and generation is still sequential, token by token. <sub>F4</sub>

**Nora:** So the practical default shifts: reach for attention-based encoder-decoder stacks, train bigger models cheaply, the big configuration has hundreds of millions of parameters and still trained in days, and the code was released. <sub>F34, F38</sub>

**Nora:** Training drops from weeks to days, single models beat ensembles, and the stated limits are long sequences and non-text modalities. But what stays when the numbers fade? <sub>F24, F27, F30, F20, F4</sub>

### S9 What stays (wrap_up, lead Nora, 205 of 225 words)

**Theo:** Back to your opening question: attention was already bolted onto recurrent translators since twenty fourteen, so the authors' move was not inventing attention but simply deleting the recurrence around it. <sub>F1, F7</sub>

**Nora:** And the reported numbers say that this deletion alone was enough to take the state of the art on translation, beating every previous model and ensemble in their comparison table. <sub>F27, F30</sub>

**Theo:** Heh, so the whole paper is an exercise in subtraction, removing the sequential chain rather than adding some new clever part to the old design.

**Nora:** What stays, in fresh words: they stopped reading sentences in order, every word just looks at every other directly, and that single change made translation better and dramatically cheaper to train. <sub>F6, F18, F20</sub>

**Theo:** And the evidence backing that claim, compressed into one line?

**Nora:** A new state-of-the-art score on English-to-German, beating the best ensembles by a wide margin at only a fraction of their compute, plus a strong parsing result even on small training data. <sub>F27, F30, F35</sub>

**Theo:** Who would actually use this on Monday? Anyone training a translation system, that is exactly who.

**Nora:** So the puzzle from the cold open is answered: they deleted the recurrence, let every word attend to every other, the quality and the speed followed, and so on, and so forth. <sub>F6, F7, F20</sub>

</details>

## Plan

**Episode title:** Attention Is All You Need

**The one thing to remember:** The Transformer drops recurrence and lets every word attend to every other directly, winning on quality in a fraction of the training time.

**Cold open:** Theo's skepticism. **Sign-off:** Nora. **Length:** 2255 words, about 15.0 minutes (target 2250).

**Disagreement:** Is the headline translation win robust or a single-test-set fluke? Theo argues one WMT 2014 test set with no variance reported could be a lucky draw; Nora argues the margin is more than 2.0 BLEU over ensembles and the base model wins at about a twenty-third of the compute, so the claim stands even if the test set was lucky.

| # | Part | Layer | Title | Lead | Words | Moments |
|---|---|---|---|---|---|---|
| S1 | cold_open | - | Didn't attention already exist? | Theo | 68 | hook, light_moment |
| S2 | problem | - | The one-token-at-a-time tax | Nora | 150 | one_thing_hint |
| S3 | problem | - | The pieces existed, unassembled | Theo | 150 | - |
| S4 | key_idea | build | Every word looks at every word | Nora | 550 | analogy, analogy_breaks, mini_example, one_thing_worked_out |
| S5 | key_idea | stress | What breaks if you touch it | Theo | 260 | - |
| S6 | key_idea | land | One sentence, watched closely | Nora | 200 | light_moment |
| S7 | does_it_work | - | The verdict, then the fine print | Theo | 382 | prediction, disagreement, light_moment |
| S8 | so_what | - | What changes on Monday | Nora | 270 | interim_summary |
| S9 | wrap_up | - | What stays | Nora | 225 | cold_open_callback, one_thing_repeated |

| Part | Profile share | Plan |
|---|---|---|
| cold_open | 68 | 68 |
| problem | 292 | 300 |
| key_idea | 1012 | 1010 |
| does_it_work | 382 | 382 |
| so_what | 270 | 270 |
| wrap_up | 225 | 225 |

### S1 Didn't attention already exist? (cold_open, Theo, 68 words)

*Goal:* The listener hears that attention itself is old news and that the paper's claim is a model with no recurrence at all; the open question — how an order-blind model can translate, and why it would train faster — is handed unanswered to the problem.

- Theo opens with the skeptic's fact: attention has been bolted onto recurrent translators since 2014, so the word 'attention' itself is not what is new.
- Nora states the paper's actual claim: a transduction model with no recurrence and no convolution at all, built solely on attention. (F1)
  - F1: The Transformer is a new simple network architecture based solely on attention mechanisms, dispensing with recurrence and convolutions entirely. *(Abstract, page 1)*
- Theo's closing question, left hanging: how does a model that never reads in order know what comes next — and why would that be faster to train? That question is the episode's puzzle.

- **hook**: Three turns before the jingle: Theo notes attention has been in translators since 2014, so what is actually new? Nora states the claim — no recurrence at all. Theo's closing question (how does an order-blind model work, and why is it faster?) is left unanswered and becomes the puzzle the episode answers.
- **light_moment**: Theo's dry 'Heh' at the hype around attention, and a playful jab that 2014 called and wants its mechanism back — teasing about the framing, never about the explanation or either host's knowledge.

*Sources:* Section 1; Section 2

### S2 The one-token-at-a-time tax (problem, Nora, 150 words)

*Goal:* The listener understands why sequence models were slow: recurrence forces one-token-at-a-time computation within every training example, and memory caps the batching that could hide it. Ends on: so what would it take to remove the sequential part entirely?

- Recurrent models compute position i only after position i-1, so within a single training example nothing can be parallelized. (F5)
  - F5: Recurrent models inherently preclude parallelization within training examples, which becomes critical at longer sequence lengths, as memory constraints limit batching across examples. *(Section 1, page 2)*
- The only parallelism left is batching across examples, but memory caps the batch size, and at longer sequence lengths the sequential bottleneck becomes the critical limit. (F5)
  - F5: Recurrent models inherently preclude parallelization within training examples, which becomes critical at longer sequence lengths, as memory constraints limit batching across examples. *(Section 1, page 2)*
- So wall-clock training grows with sequence length while GPUs sit idle waiting on the chain — this is the cost the paper goes after. (F5)
  - F5: Recurrent models inherently preclude parallelization within training examples, which becomes critical at longer sequence lengths, as memory constraints limit batching across examples. *(Section 1, page 2)*

- **one_thing_hint**: Nora says the one thing to remember up front, before any mechanism is explained: the winning model never reads the sentence in order — every word just looks at every other word — and that is exactly what makes it fast and better. The rest of the episode has to earn that sentence.

*Sources:* Section 1; Section 2

### S3 The pieces existed, unassembled (problem, Theo, 150 words)

*Goal:* The listener sees that every ingredient already existed — attention inside RNNs, parallel convolutions with growing path length — but nobody had assembled attention alone. Ends on: what would such a model have to look like?

- Attention already existed: since 2014 it was used inside recurrent translators to align source and target, modeling dependencies regardless of distance — but it never replaced the recurrence.
- Convolutional sequence-to-sequence models parallelized the hidden states, but the operations needed to relate two positions grow linearly with their distance; other linear-time models paid with logarithmic path length.
- So the open question the paper poses: is there a model that relates any two positions in a constant number of operations and still trains fully in parallel — attention with nothing else? What would it have to look like?

*Sources:* Section 1; Section 2; Section 4

### S4 Every word looks at every word (key_idea, build, Nora, 550 words)

*Goal:* The listener can rebuild the attention-only mechanism from its pieces and say why each piece must be there — positional encodings replace the chain's order, the scaling keeps the softmax alive, multi-head fixes averaging, and every position connects to every other in constant operations. Ends on the claim, and the question of whether it survives being poked.

*Numbers the listener hears:* eight and four; sixteen; about seventy-three percent

- Picture attention as a search engine: the query is the word currently being processed asking a question, the keys are labels attached to every word in the sentence, the values are their contents; the output is the relevance-weighted sum of the values. (F12)
  - F12: Scaled Dot-Product Attention computes the dot products of the query with all keys, divides each by sqrt(d_k), and applies a softmax function to obtain weights on the values. *(Section 3.2.1, page 4)*
- The analogy breaks in a specific, instructive way: a search engine returns discrete keyword-matched pages, but attention averages ALL values with learned, differentiable weights — there is no discrete result list and no string matching; trusting the analogy past that point gets the method wrong. (F12, F14)
  - F12: Scaled Dot-Product Attention computes the dot products of the query with all keys, divides each by sqrt(d_k), and applies a softmax function to obtain weights on the values. *(Section 3.2.1, page 4)*
  - F14: Multi-head attention linearly projects queries, keys and values h times with different learned linear projections, performs the attention function in parallel on each projected version, then concatenates and projects the results. *(Section 3.2.2, pages 4-5)*
- Rebuild the model. Removing the recurrence removes the chain that carried word order, so order must be injected another way: sinusoidal positional encodings are added to the input embeddings, with wavelengths in a geometric progression from 2π to 10000·2π, and because the encoding at pos+k is a linear function of the encoding at pos, the model can learn to attend by relative position. (F18, F19)
  - F18: Positional encodings use sine and cosine functions of different frequencies, with wavelengths forming a geometric progression from 2π to 10000·2π. *(Section 3.5, page 6)*
  - F19: Sinusoidal positional encoding was chosen because for any fixed offset k, PE_(pos+k) can be represented as a linear function of PE_pos, allowing the model to easily learn to attend by relative positions. *(Section 3.5, page 6)*
- The core computation is scaled dot-product attention: dot products of the query with all keys, each divided by the square root of the key dimension, a softmax to turn them into weights, and a weighted sum of the values. The scaling exists because for large key dimensions the dot products grow large and push the softmax into regions where it has extremely small gradients. (F12, F13)
  - F12: Scaled Dot-Product Attention computes the dot products of the query with all keys, divides each by sqrt(d_k), and applies a softmax function to obtain weights on the values. *(Section 3.2.1, page 4)*
  - F13: For large values of d_k, dot products grow large in magnitude, pushing the softmax function into regions where it has extremely small gradients; scaling by 1/sqrt(d_k) counteracts this effect. *(Section 3.2.1, page 4)*
- Worked example with tiny numbers: two keys with dot products 8 and 4, key dimension 16, so divide by 4; the scaled scores are 2 and 1, the softmax gives about 73% and 27%, and the output is that blend of the two values. Notice in the result that the arithmetic produced a soft blend and that the scaling kept the scores small enough for the softmax to stay in its sensitive region. (F12, F13)
  - F12: Scaled Dot-Product Attention computes the dot products of the query with all keys, divides each by sqrt(d_k), and applies a softmax function to obtain weights on the values. *(Section 3.2.1, page 4)*
  - F13: For large values of d_k, dot products grow large in magnitude, pushing the softmax function into regions where it has extremely small gradients; scaling by 1/sqrt(d_k) counteracts this effect. *(Section 3.2.1, page 4)*
- A single attention head averages attention-weighted positions, which reduces effective resolution, so the model runs eight heads in parallel on different learned projections (64 dimensions each), concatenates and re-projects, letting it jointly attend to different representation subspaces at different positions. (F6, F14, F15, F16)
  - F6: In the Transformer, the number of operations required to relate signals from two arbitrary input or output positions is reduced to a constant number, albeit at the cost of reduced effective resolution due to averaging attention-weighted positions. *(Section 2, page 2)*
  - F14: Multi-head attention linearly projects queries, keys and values h times with different learned linear projections, performs the attention function in parallel on each projected version, then concatenates and projects the results. *(Section 3.2.2, pages 4-5)*
  - F15: The model employs h = 8 parallel attention layers (heads), with d_k = d_v = d_model/h = 64 for each head. *(Section 3.2.2, page 5)*
  - F16: Multi-head attention allows the model to jointly attend to information from different representation subspaces at different positions; with a single attention head, averaging inhibits this. *(Section 3.2.2, page 5)*
- The full structure: an encoder stack of 6 layers, each with multi-head self-attention followed by a position-wise feed-forward network (model dimension 512, inner dimension 2048), residual connections and layer normalization around each sub-layer; a decoder stack of 6 layers that adds masked self-attention — position i may attend only to positions before i — and a sub-layer attending over the encoder output. (F8, F9, F10, F11, F17)
  - F8: The encoder is composed of a stack of N = 6 identical layers, each with a multi-head self-attention mechanism and a position-wise fully connected feed-forward network. *(Section 3.1, page 3)*
  - F9: All sub-layers in the model, as well as the embedding layers, produce outputs of dimension d_model = 512. *(Section 3.1, page 3)*
  - F10: The decoder is composed of a stack of N = 6 identical layers with an additional third sub-layer performing multi-head attention over the output of the encoder stack. *(Section 3.1, page 3)*
  - F11: The decoder self-attention sub-layer is modified to prevent positions from attending to subsequent positions, ensuring predictions for position i depend only on known outputs at positions less than i. *(Section 3.1, page 3)*
  - F17: The position-wise feed-forward network consists of two linear transformations with a ReLU activation in between, with input/output dimensionality d_model = 512 and inner-layer dimensionality d_ff = 2048. *(Section 3.3, page 5)*
- Why this shape: any two positions are now connected in a constant number of operations with constant maximum path length and constant sequential operations, so everything inside a layer runs in parallel; and since sentence length is usually smaller than the representation dimension, these layers are also faster per layer than recurrent ones. The claim: the first transduction model relying entirely on self-attention, with no RNNs and no convolutions. (F1, F6, F7, F20, F21)
  - F1: The Transformer is a new simple network architecture based solely on attention mechanisms, dispensing with recurrence and convolutions entirely. *(Abstract, page 1)*
  - F6: In the Transformer, the number of operations required to relate signals from two arbitrary input or output positions is reduced to a constant number, albeit at the cost of reduced effective resolution due to averaging attention-weighted positions. *(Section 2, page 2)*
  - F7: The Transformer is the first transduction model relying entirely on self-attention to compute representations of its input and output without using sequence-aligned RNNs or convolution. *(Section 2, page 2)*
  - F20: Self-attention layers have complexity O(n²·d) per layer, O(1) sequential operations, and maximum path length O(1), compared to O(n·d²), O(n), and O(n) respectively for recurrent layers. *(Table 1, page 6)*
  - F21: Self-attention layers are faster than recurrent layers when the sequence length n is smaller than the representation dimensionality d, which is most often the case with sentence representations used by state-of-the-art models. *(Section 4, page 7)*

- **analogy**: Search engine analogy, placed before any jargon: query = the word being processed asking a question, keys = labels on every word, values = their contents, output = the relevance-weighted sum of values (search term, page titles, page contents, blended answer).
- **analogy_breaks**: Said out loud in the same breath: a search engine returns discrete keyword-matched pages, but attention averages ALL values with learned, differentiable weights — no discrete result list, no string overlap. That mismatch is the instructive break: anyone trusting the analogy past it would expect hard retrieval, and the method is a soft blend.
- **mini_example**: Worked example with ear-followable arithmetic: two keys with dot products 8 and 4, key dimension 16, divide by 4, scaled scores 2 and 1, softmax about 73/27, output is that blend of the two values. The listener is to notice in the result that the arithmetic produced a soft blend and that the scaling kept the scores in the softmax's sensitive region — the mechanism standing in the numbers, not a recital of the paper's tables.
- **one_thing_worked_out**: Nora works the one thing out properly at the end of the build: dropping the recurrence and letting every word attend to every other directly is what buys both the quality and the training speed — constant path length, full parallelism, order injected by positional encodings.

*Sources:* Section 3.1; Section 3.2.1; Section 3.2.2; Section 3.3; Section 3.5; Section 4; Table 1

### S5 What breaks if you touch it (key_idea, stress, Theo, 260 words)

*Goal:* The listener has had the sharpest objections tested by perturbation: delete the positional encoding and order vanishes; delete the scaling and the softmax saturates at about ninety-eight percent; use one head and averaging wins. Ends on: the mechanism survives — now watch it work on one real sentence.

*Numbers the listener hears:* ninety-eight percent; twenty-five point seven against twenty-five point eight

- Objection one: without recurrence, where does word order come from? Perturb the design by deleting the positional encodings and the model becomes a bag of words — the sinusoidal encoding is the piece that replaces the chain, and its linearity in the offset is what makes relative-position attention learnable. (F18, F19)
  - F18: Positional encodings use sine and cosine functions of different frequencies, with wavelengths forming a geometric progression from 2π to 10000·2π. *(Section 3.5, page 6)*
  - F19: Sinusoidal positional encoding was chosen because for any fixed offset k, PE_(pos+k) can be represented as a linear function of PE_pos, allowing the model to easily learn to attend by relative positions. *(Section 3.5, page 6)*
- Objection two: is the 1/sqrt(d_k) scaling just cosmetic? Perturb the equation by removing it: with key dimension 64, dot products of 16 and 8 unscaled give softmax shares of about 98% and 2% — the softmax is saturated and its gradients are tiny, so learning stalls; scaled to 2 and 1, the same scores give 73/27. The scaling is load-bearing, not decoration. (F13)
  - F13: For large values of d_k, dot products grow large in magnitude, pushing the softmax function into regions where it has extremely small gradients; scaling by 1/sqrt(d_k) counteracts this effect. *(Section 3.2.1, page 4)*
- Objection three: why eight heads at all? With a single head, averaging attention-weighted positions inhibits attending to different subspaces — multi-head is the fix. And the historical wrong answer: everyone assumed positions must be learned parameters; the paper's own variation finds fixed sinusoids and learned embeddings nearly identical, 25.7 against 25.8 BLEU — say it plainly, the two numbers are close, and that closeness is exactly what makes the fixed encoding worth hearing. (F6, F16, F37)
  - F6: In the Transformer, the number of operations required to relate signals from two arbitrary input or output positions is reduced to a constant number, albeit at the cost of reduced effective resolution due to averaging attention-weighted positions. *(Section 2, page 2)*
  - F16: Multi-head attention allows the model to jointly attend to information from different representation subspaces at different positions; with a single attention head, averaging inhibits this. *(Section 3.2.2, page 5)*
  - F37: Learned positional embeddings produced nearly identical results to sinusoidal positional encoding (4.92 PPL and 25.7 BLEU vs 4.92 PPL and 25.8 BLEU on the development set). *(Table 3 row (E), page 9)*

*Sources:* Section 3.2.1; Section 3.2.2; Section 3.5; Table 3 row (E)

### S6 One sentence, watched closely (key_idea, land, Nora, 200 words)

*Goal:* The listener has watched the mechanism process one concrete sentence and now holds its prediction: long-range links like 'it' to 'animal' should be learnable in a single step regardless of distance. Ends on: the mechanism predicts success — does it hold?

*Numbers the listener hears:* nine sequential steps; a single step

- Take one sentence: 'The animal didn't cross the street because it was too tired.' The encoder reads all ten words at once — every position attends to every other in a single step, where a recurrent chain would need nine sequential steps to carry information from the first word to the last. (F6, F20)
  - F6: In the Transformer, the number of operations required to relate signals from two arbitrary input or output positions is reduced to a constant number, albeit at the cost of reduced effective resolution due to averaging attention-weighted positions. *(Section 2, page 2)*
  - F20: Self-attention layers have complexity O(n²·d) per layer, O(1) sequential operations, and maximum path length O(1), compared to O(n·d²), O(n), and O(n) respectively for recurrent layers. *(Table 1, page 6)*
- The decoder generates left to right: its self-attention is masked so each position sees only earlier outputs, while encoder-decoder attention lets every new word look at all source positions at once. (F10, F11)
  - F10: The decoder is composed of a stack of N = 6 identical layers with an additional third sub-layer performing multi-head attention over the output of the encoder stack. *(Section 3.1, page 3)*
  - F11: The decoder self-attention sub-layer is modified to prevent positions from attending to subsequent positions, ensuring predictions for position i depend only on known outputs at positions less than i. *(Section 3.1, page 3)*
- At 'it', the model must link it back to 'animal' across eight intervening words. The prediction the mechanism makes: one attention step connects them regardless of distance, so long-range links should be learnable without the degradation recurrent models show — and if the mechanism is right, some attention heads should specialize in exactly such long-distance links. (F6, F20)
  - F6: In the Transformer, the number of operations required to relate signals from two arbitrary input or output positions is reduced to a constant number, albeit at the cost of reduced effective resolution due to averaging attention-weighted positions. *(Section 2, page 2)*
  - F20: Self-attention layers have complexity O(n²·d) per layer, O(1) sequential operations, and maximum path length O(1), compared to O(n·d²), O(n), and O(n) respectively for recurrent layers. *(Table 1, page 6)*

- **light_moment**: Theo's quip on the anaphora sentence: the classic hard case — even his cat resolves this 'it'. Keeps the concrete case playful without touching the mechanism or the explanation.

*Sources:* Section 3.1; Section 3.2.3; Section 4

### S7 The verdict, then the fine print (does_it_work, Theo, 382 words)

*Goal:* The listener knows the verdict — state-of-the-art BLEU on both translation directions at a fraction of the compute, plus parsing generalization — and the honest caveats: one test set, and the attention design itself matters. Ends on: what does that change for you?

*Numbers the listener hears:* twenty-eight point four BLEU; more than two BLEU; about twenty-three times the compute

- Verdict first: yes — on the paper's own terms it works, and the cost comparison is fair. (F27, F30)
  - F27: The big Transformer model achieves 28.4 BLEU on WMT 2014 English-to-German, outperforming the best previously reported models (including ensembles) by more than 2.0 BLEU, with a training cost of 2.3·10^19 FLOPs. *(Section 6.1 and Table 2, page 8)*
  - F30: The base Transformer model achieves 27.3 BLEU on English-to-German at a training cost of 3.3·10^18 FLOPs, surpassing all previously published models and ensembles at a fraction of their training cost. *(Table 2, page 8)*
- The headline: the big model scores 28.4 BLEU on WMT 2014 English-to-German, more than 2.0 BLEU above the best previously reported models including ensembles. (F2, F27)
  - F2: On the WMT 2014 English-to-German translation task, the model achieves 28.4 BLEU, improving over the existing best results, including ensembles, by over 2 BLEU. *(Abstract, page 1)*
  - F27: The big Transformer model achieves 28.4 BLEU on WMT 2014 English-to-German, outperforming the best previously reported models (including ensembles) by more than 2.0 BLEU, with a training cost of 2.3·10^19 FLOPs. *(Section 6.1 and Table 2, page 8)*
- English-to-French: 41.8 BLEU, a new single-model state of the art after 3.5 days on eight GPUs; the paper itself says 41.0 in the results text, so take your pick. (F3, F28, F29, F24)
  - F3: On the WMT 2014 English-to-French translation task, the model establishes a new single-model state-of-the-art BLEU score of 41.8 after training for 3.5 days on eight GPUs. *(Abstract, page 1)*
  - F28: The big Transformer model achieves 41.8 BLEU on WMT 2014 English-to-French according to the abstract and Table 2. *(Abstract, page 1 and Table 2, page 8)*
  - F29: Section 6.1 text states the big model achieves a BLEU score of 41.0 on WMT 2014 English-to-French, which differs from the 41.8 reported in the abstract and Table 2. *(Section 6.1, page 8)*
  - F24: Models were trained on one machine with 8 NVIDIA P100 GPUs; base models took about 0.4 seconds per step for 100,000 steps (12 hours), while big models took 1.0 second per step for 300,000 steps (3.5 days). *(Section 5.2, page 7)*
- Cost: the base model reaches 27.3 BLEU at 3.3e18 FLOPs — beating every published model and ensemble — while the ConvS2S ensemble needed 7.7e19 FLOPs for 26.36 and the GNMT+RL ensemble 1.8e20 for 26.30: about twenty-three times the compute for a worse score; the base model trained in about 12 hours on eight P100 GPUs. (F24, F30, F31)
  - F24: Models were trained on one machine with 8 NVIDIA P100 GPUs; base models took about 0.4 seconds per step for 100,000 steps (12 hours), while big models took 1.0 second per step for 300,000 steps (3.5 days). *(Section 5.2, page 7)*
  - F30: The base Transformer model achieves 27.3 BLEU on English-to-German at a training cost of 3.3·10^18 FLOPs, surpassing all previously published models and ensembles at a fraction of their training cost. *(Table 2, page 8)*
  - F31: The ConvS2S Ensemble achieves 26.36 BLEU on English-to-German at 7.7·10^19 FLOPs, and the GNMT + RL Ensemble achieves 26.30 BLEU at 1.8·10^20 FLOPs. *(Table 2, page 8)*
- Theo's caveat: one test set, no variance reported — the margin could be a lucky draw. Nora's answer: over two BLEU against ensembles is a chasm in translation, and the base model wins at a fraction of anyone's compute, so the cost claim stands even if the test set was lucky. (F27, F30, F31)
  - F27: The big Transformer model achieves 28.4 BLEU on WMT 2014 English-to-German, outperforming the best previously reported models (including ensembles) by more than 2.0 BLEU, with a training cost of 2.3·10^19 FLOPs. *(Section 6.1 and Table 2, page 8)*
  - F30: The base Transformer model achieves 27.3 BLEU on English-to-German at a training cost of 3.3·10^18 FLOPs, surpassing all previously published models and ensembles at a fraction of their training cost. *(Table 2, page 8)*
  - F31: The ConvS2S Ensemble achieves 26.36 BLEU on English-to-German at 7.7·10^19 FLOPs, and the GNMT + RL Ensemble achieves 26.30 BLEU at 1.8·10^20 FLOPs. *(Table 2, page 8)*
- In one breath, the variations and the generalization: a single attention head costs 0.9 BLEU and shrinking the key dimension hurts, so the attention design itself matters; and on English constituency parsing with only about 40K training sentences the model reaches 91.3 F1, beating the BerkeleyParser where RNN sequence-to-sequence models failed. (F32, F33, F35, F36)
  - F32: In model variations, single-head attention (h=1) achieves 24.9 BLEU on the development set, 0.9 BLEU worse than the base model's 25.8, while 16 heads achieves 25.8 and 32 heads achieves 25.4. *(Table 3, page 9)*
  - F33: Reducing the attention key size d_k to 16 (with h=8) hurts quality to 25.1 BLEU, suggesting that determining compatibility is not easy and a more sophisticated compatibility function than dot product may be beneficial. *(Table 3 rows (B), page 9)*
  - F35: On English constituency parsing, the Transformer (4 layers) achieves 91.3 F1 on WSJ Section 23 when trained only on WSJ (about 40K sentences), and 92.7 F1 in the semi-supervised setting, outperforming all previously reported models except the Recurrent Neural Network Grammar (93.3 F1). *(Table 4, page 10)*
  - F36: The Transformer outperforms the Berkeley-Parser even when training only on the WSJ training set of 40K sentences, unlike RNN sequence-to-sequence models. *(Section 6.3, page 10)*

- **prediction**: Setup by Theo, question put to Nora and the listener: before the number, how much better than the previous best ensemble do you expect — a few tenths of a BLEU point, one point, or two? Nora guesses small. Reveal: more than 2.0 BLEU, to 28.4 — the gut answer is wrong by a factor of several, which is why the margin is worth hearing.
- **disagreement**: Real disagreement argued with the paper's numbers: Theo argues the headline win could be a single-test-set fluke (one WMT 2014 test set, no variance reported); Nora argues the margin is more than two BLEU over ensembles — a chasm in translation — and the base model beats everything at about a twenty-third of the compute, so the cost claim stands regardless of test-set luck.
- **light_moment**: The paper reports English-to-French as 41.8 in the abstract and Table 2 but 41.0 in the Section 6.1 text — even the authors could not pick one number; Theo deadpans that the listener can take their pick.

*Sources:* Abstract; Section 5.2; Section 6.1; Section 6.3; Table 2; Table 3; Table 4

### S8 What changes on Monday (so_what, Nora, 270 words)

*Goal:* The listener knows what changes in practice: training drops from weeks to days, single models beat ensembles, and the stated limits are long sequences and non-text modalities. Ends on: what stays when the numbers fade?

*Numbers the listener hears:* about twelve hours; three and a half days

- The practical verdict: for training, experiments that took weeks now take days — the base model trains in about twelve hours on eight GPUs and the big one in three and a half days — so you iterate on architecture instead of waiting on it. (F24, F34)
  - F24: Models were trained on one machine with 8 NVIDIA P100 GPUs; base models took about 0.4 seconds per step for 100,000 steps (12 hours), while big models took 1.0 second per step for 300,000 steps (3.5 days). *(Section 5.2, page 7)*
  - F34: The big model configuration has N=6, d_model=1024, d_ff=4096, h=16, P_drop=0.3, trained for 300K steps, achieving 26.4 BLEU (dev) with 213 million parameters. *(Table 3, page 9)*
- For using such systems: quality per unit compute jumped by an order of magnitude — a single model now beats the ensembles that used to define the state of the art. (F27, F30)
  - F27: The big Transformer model achieves 28.4 BLEU on WMT 2014 English-to-German, outperforming the best previously reported models (including ensembles) by more than 2.0 BLEU, with a training cost of 2.3·10^19 FLOPs. *(Section 6.1 and Table 2, page 8)*
  - F30: The base Transformer model achieves 27.3 BLEU on English-to-German at a training cost of 3.3·10^18 FLOPs, surpassing all previously published models and ensembles at a fraction of their training cost. *(Table 2, page 8)*
- The limits the paper itself states: self-attention costs O(n^2 d) per layer, so very long sequences get expensive — the suggested fix is restricting each position to a neighborhood of size r; evaluation covers text only, translation and parsing, with images, audio and video left as future work; and generation is still sequential, one token at a time. (F20, F4)
  - F20: Self-attention layers have complexity O(n²·d) per layer, O(1) sequential operations, and maximum path length O(1), compared to O(n·d²), O(n), and O(n) respectively for recurrent layers. *(Table 1, page 6)*
  - F4: The Transformer generalizes well to other tasks by applying it successfully to English constituency parsing both with large and limited training data. *(Abstract, page 1)*
- What to do differently: default to attention-based encoder-decoder stacks, expect to train bigger models cheaply — the big configuration has 213 million parameters and still took only 3.5 days — and note that the training code was released. (F34, F38)
  - F34: The big model configuration has N=6, d_model=1024, d_ff=4096, h=16, P_drop=0.3, trained for 300K steps, achieving 26.4 BLEU (dev) with 213 million parameters. *(Table 3, page 9)*
  - F38: The code used to train and evaluate the models is available at https://github.com/tensorflow/tensor2tensor. *(Section 7, page 10)*

- **interim_summary**: Right after the results segment, before the practical meaning: where we are — a recurrence-free model connects every word to every other in one step; it beat every ensemble on translation at roughly a twenty-third of the compute and parses English without task-specific tuning. Then the segment moves to what that changes.

*Sources:* Section 5.2; Section 6.1; Section 6.3; Section 7; Table 2; Table 3

### S9 What stays (wrap_up, Nora, 225 words)

*Goal:* The listener leaves with the cold open answered, the one thing to remember repeated in fresh words, and Nora's sign-off as the final turn.

- Back to Theo's opening: attention already existed in 2014 — the paper's move was not inventing attention but deleting the recurrence around it, and the reported numbers say that was enough. (F1, F7, F27)
  - F1: The Transformer is a new simple network architecture based solely on attention mechanisms, dispensing with recurrence and convolutions entirely. *(Abstract, page 1)*
  - F7: The Transformer is the first transduction model relying entirely on self-attention to compute representations of its input and output without using sequence-aligned RNNs or convolution. *(Section 2, page 2)*
  - F27: The big Transformer model achieves 28.4 BLEU on WMT 2014 English-to-German, outperforming the best previously reported models (including ensembles) by more than 2.0 BLEU, with a training cost of 2.3·10^19 FLOPs. *(Section 6.1 and Table 2, page 8)*
- The one thing, in other words: they stopped reading sentences in order — every word just looks at every other word — and that is what made translation better and dramatically cheaper to train. (F6, F18, F20)
  - F6: In the Transformer, the number of operations required to relate signals from two arbitrary input or output positions is reduced to a constant number, albeit at the cost of reduced effective resolution due to averaging attention-weighted positions. *(Section 2, page 2)*
  - F18: Positional encodings use sine and cosine functions of different frequencies, with wavelengths forming a geometric progression from 2π to 10000·2π. *(Section 3.5, page 6)*
  - F20: Self-attention layers have complexity O(n²·d) per layer, O(1) sequential operations, and maximum path length O(1), compared to O(n·d²), O(n), and O(n) respectively for recurrent layers. *(Table 1, page 6)*
- The evidence in one line: 28.4 BLEU on English-to-German, more than two points over the ensembles, at a fraction of their compute, plus 91.3 F1 on parsing with small data. (F27, F30, F35)
  - F27: The big Transformer model achieves 28.4 BLEU on WMT 2014 English-to-German, outperforming the best previously reported models (including ensembles) by more than 2.0 BLEU, with a training cost of 2.3·10^19 FLOPs. *(Section 6.1 and Table 2, page 8)*
  - F30: The base Transformer model achieves 27.3 BLEU on English-to-German at a training cost of 3.3·10^18 FLOPs, surpassing all previously published models and ensembles at a fraction of their training cost. *(Table 2, page 8)*
  - F35: On English constituency parsing, the Transformer (4 layers) achieves 91.3 F1 on WSJ Section 23 when trained only on WSJ (about 40K sentences), and 92.7 F1 in the semi-supervised setting, outperforming all previously reported models except the Recurrent Neural Network Grammar (93.3 F1). *(Table 4, page 10)*
- Nora closes with the show's catchphrase worked into the final sentence: and so on, and so forth.

- **cold_open_callback**: Return to Theo's opening skepticism: attention already existed in 2014 — the paper's move was deleting the recurrence around it, not inventing attention — and the reported numbers say that was enough. The puzzle from the cold open is now answered.
- **one_thing_repeated**: Nora repeats the one thing in fresh words: they stopped reading sentences in order — every word just looks at every other word — and that is what made translation better and dramatically cheaper to train. The final sentence works in the catchphrase 'and so on, and so forth', and Nora has the last turn.

*Sources:* Abstract; Section 6.1; Section 7

## Brief (source 1)

**Research question.** Can a sequence transduction model based entirely on attention mechanisms, without recurrence or convolutions, achieve state-of-the-art translation quality while being significantly more parallelizable and faster to train than existing recurrent and convolutional architectures?

**Why it matters.** Sequence transduction models like machine translation were dominated by recurrent networks that process tokens one by one, making training slow and hard to parallelize. If attention alone could replace recurrence, models could train orders of magnitude faster on modern GPUs while achieving better quality, and the same architecture could generalize to other tasks like parsing.

**The one thing to remember.** The Transformer replaces recurrence with attention, connecting all positions in constant time to achieve state-of-the-art translation quality in a fraction of the training time.

### Method

**Intuition.** Instead of processing a sentence step-by-step like a recurrent network, the Transformer lets every position in the input directly look at every other position using an attention mechanism. This removes the sequential bottleneck entirely, allowing all positions to be processed in parallel. To keep track of word order without recurrence, fixed sinusoidal positional encodings are added to the input embeddings. (F5, F6, F7, F18)

**How it works.** The model has an encoder and a decoder, each a stack of 6 identical layers. The encoder first converts input tokens to vectors and adds positional encodings. Each encoder layer then applies multi-head self-attention—where each position attends to all positions in the previous layer using scaled dot-product attention (queries, keys, and values are linearly projected, compatibility is computed as dot product divided by the square root of the key dimension, and a softmax produces weights to sum the values)—followed by a position-wise feed-forward network, with residual connections and layer normalization around each sub-layer. The decoder also has 6 layers, but each layer first applies masked self-attention (each position can only attend to previous positions to preserve auto-regressive generation), then encoder-decoder attention (queries from the decoder attend to keys and values from the encoder output), then a feed-forward network. Multi-head attention runs 8 such attention mechanisms in parallel on different learned projections, allowing the model to attend to different representation subspaces simultaneously. (F8, F9, F10, F11, F12, F13, F14, F15, F16, F17)

**Why it works.** Self-attention connects any two positions with a constant number of operations and a constant maximum path length (O(1)), whereas recurrent layers require O(n) sequential operations and path length O(n). This makes it easier to learn long-range dependencies and allows massive parallelization during training. The scaling by 1/sqrt(d_k) prevents the softmax from saturating when dot products grow large. Multi-head attention counteracts the reduced effective resolution caused by averaging attention-weighted positions by allowing the model to jointly attend to information from different representation subspaces at different positions. (F6, F13, F16, F20, F21)

**What is new.** This is the first transduction model relying entirely on self-attention without sequence-aligned RNNs or convolutions. It achieves a new state-of-the-art BLEU score of 28.4 on English-to-German (improving over ensembles by over 2 BLEU) and 41.8 on English-to-French, while training at a fraction of the cost of previous best models—the base model trains in 12 hours on 8 GPUs at 3.3·10^18 FLOPs compared to 7.7·10^19 FLOPs for the ConvS2S ensemble. (F7, F27, F28, F30, F31)

### Key results

- **F2** On the WMT 2014 English-to-German translation task, the model achieves 28.4 BLEU, improving over the existing best results, including ensembles, by over 2 BLEU. *(Abstract, page 1)*
- **F3** On the WMT 2014 English-to-French translation task, the model establishes a new single-model state-of-the-art BLEU score of 41.8 after training for 3.5 days on eight GPUs. *(Abstract, page 1)*
- **F27** The big Transformer model achieves 28.4 BLEU on WMT 2014 English-to-German, outperforming the best previously reported models (including ensembles) by more than 2.0 BLEU, with a training cost of 2.3·10^19 FLOPs. *(Section 6.1 and Table 2, page 8)*
- **F28** The big Transformer model achieves 41.8 BLEU on WMT 2014 English-to-French according to the abstract and Table 2. *(Abstract, page 1 and Table 2, page 8)*
- **F29** Section 6.1 text states the big model achieves a BLEU score of 41.0 on WMT 2014 English-to-French, which differs from the 41.8 reported in the abstract and Table 2. *(Section 6.1, page 8)*
- **F30** The base Transformer model achieves 27.3 BLEU on English-to-German at a training cost of 3.3·10^18 FLOPs, surpassing all previously published models and ensembles at a fraction of their training cost. *(Table 2, page 8)*
- **F35** On English constituency parsing, the Transformer (4 layers) achieves 91.3 F1 on WSJ Section 23 when trained only on WSJ (about 40K sentences), and 92.7 F1 in the semi-supervised setting, outperforming all previously reported models except the Recurrent Neural Network Grammar (93.3 F1). *(Table 4, page 10)*

### Weaknesses

- Self-attention has O(n²·d) complexity per layer, making it expensive for very long sequences; the paper suggests restricting attention to a neighborhood of size r as future work to increase path length to O(n/r). (F20)
- The model suffers from reduced effective resolution due to averaging attention-weighted positions, which is only partially counteracted by multi-head attention. (F6)
- Performance drops with too many attention heads: 32 heads achieves 25.4 BLEU compared to 25.8 for 8 or 16 heads, and single-head attention is 0.9 BLEU worse than the base model. (F32)
- The paper reports a discrepancy for English-to-French BLEU: 41.8 in the abstract and Table 2 versus 41.0 in the Section 6.1 text. (F28, F29)
- Evaluation is limited to text tasks (translation and parsing); extension to other modalities like images, audio, and video is left as future work. (F4)

### Surprises

- Sinusoidal positional encodings work nearly identically to learned positional embeddings (25.7 vs 25.8 BLEU), despite being fixed and parameter-free. (F37)
- Eight attention heads is optimal; increasing to 16 maintains performance but 32 heads actually hurts quality, and a single head is significantly worse. (F32)
- The Transformer generalizes to constituency parsing without task-specific tuning, beating the Berkeley-Parser on small data (40K sentences) where RNN sequence-to-sequence models failed. (F35, F36)
- Training cost is orders of magnitude lower than competitors: the base model uses 3.3·10^18 FLOPs compared to 7.7·10^19 FLOPs for the ConvS2S ensemble that achieves lower BLEU. (F30, F31)

### From the appendix

- Attention visualizations reveal that different heads specialize in different linguistic tasks: some track long-distance dependencies (e.g., connecting the verb 'making' to 'more difficult' across the sentence), others handle anaphora resolution (e.g., linking 'its' to its antecedent), and others exhibit behavior related to syntactic structure. (F39)

### Terms

- **Self-attention (intra-attention)**: An attention mechanism that relates different positions of a single sequence to compute a representation of that sequence, allowing each position to attend to all other positions.
- **Scaled dot-product attention**: An attention function where the compatibility between a query and a key is computed as their dot product divided by the square root of the key dimension, followed by a softmax to weight the values.
- **Multi-head attention**: Running several attention functions in parallel on different learned linear projections of the queries, keys, and values, then concatenating the results, allowing the model to attend to different representation subspaces simultaneously.
- **Positional encoding**: Information added to input embeddings to indicate the relative or absolute position of tokens in the sequence, necessary because the model contains no recurrence or convolution to capture order.
- **BLEU score**: A metric for evaluating machine translation quality by comparing n-grams in the generated output to reference translations; higher is better, with 100 being perfect.
- **Encoder-decoder architecture**: A structure where the encoder maps an input sequence to continuous representations, and the decoder generates an output sequence one element at a time, consuming previously generated symbols as additional input.
- **Residual connection**: Adding the input of a sub-layer to its output (x + Sublayer(x)) before layer normalization, which helps gradients flow through deep networks.
- **Byte-pair encoding (BPE)**: A subword tokenization method that splits words into frequent subword units, creating a shared vocabulary between source and target languages.

### Analogies

- Attention is like a search engine: the query is your search term, the keys are webpage titles, and the values are the webpage contents. The attention weights are the relevance scores that determine how much each page contributes to the final answer. *Maps:* Query = search term, Keys = webpage titles, Values = webpage contents, Output = weighted sum of the most relevant contents *Breaks:* Unlike a search engine that returns discrete results based on keyword matching, attention produces a weighted average of all values, and the 'matching' is learned and differentiable rather than based on exact string overlap.
- Multi-head attention is like a committee of experts reading the same document, each through a different colored lens (one for grammar, one for meaning, one for context), and then combining their notes into a single report. *Maps:* Heads = experts, Linear projections = different colored lenses, Concatenation = combining the reports *Breaks:* Unlike human experts who can discuss and debate, the heads run completely in parallel on different projections of the same input and only combine their outputs at the very end without any interaction between them.
- Positional encoding is like adding a timestamp to each word in a video, telling the model exactly where in the sequence each word appears. *Maps:* Position = time in video, Sinusoidal encoding = timestamp, Different frequencies = clocks running at different speeds *Breaks:* Unlike a timestamp that increases monotonically, the sinusoidal encoding is periodic and wraps around, but the model can still learn relative positions because the encoding at position pos+k is a linear function of the encoding at pos.
- The encoder-decoder is like a translator who first reads the entire source sentence to form a mental summary (the encoder), then writes the target sentence one word at a time (the decoder), looking back at specific parts of the source or what they've already written (attention). *Maps:* Encoder = reading and comprehending, Decoder = writing, Encoder-decoder attention = looking back at the source, Decoder self-attention = looking at previously written words *Breaks:* Unlike a human translator who can freely re-read any part of the source, the decoder's self-attention is masked so it can only look at previous output positions, and the 'summary' is distributed across all encoder positions rather than compressed into a single vector.

### Prior work

- Hochreiter & Schmidhuber (1997), Long short-term memory; Chung et al. (2014), Empirical evaluation of gated recurrent neural networks: These established RNNs/LSTMs/GRUs as the dominant state-of-the-art for sequence transduction, but their inherently sequential nature precludes parallelization within training examples.
- Bahdanau et al. (2014), Neural machine translation by jointly learning to align and translate: Introduced attention mechanisms to allow modeling of dependencies without regard to distance, but used them in conjunction with recurrent networks; the Transformer removes the recurrence entirely.
- Gehring et al. (2017), Convolutional sequence to sequence learning (ConvS2S): Used convolutional networks to compute hidden representations in parallel, but the number of operations to relate two positions grows linearly with distance; the Transformer reduces this to a constant.
- Kalchbrenner et al. (2017), Neural machine translation in linear time (ByteNet): Achieved linear time complexity with convolutions, but with logarithmic path length between positions; the Transformer achieves constant path length.
- Wu et al. (2016), Google's neural machine translation system (GNMT): The previous state-of-the-art ensemble model using deep LSTMs with attention, achieving 26.30 BLEU on English-to-German at 1.8·10^20 FLOPs; the Transformer surpasses this with 28.4 BLEU at 2.3·10^19 FLOPs.
- Kaiser & Bengio (2016), Extended Neural GPU; Kaiser & Sutskever (2016), Neural GPUs learn algorithms: Earlier attempts to reduce sequential computation using convolutional building blocks, which the Transformer improves upon by using self-attention instead.

### Open questions

- Can restricted self-attention (limiting each position to a neighborhood of size r) handle very long sequences efficiently while maintaining quality, increasing path length to O(n/r)?
- Can the Transformer be extended to input and output modalities other than text, such as images, audio, and video?
- Can generation be made less sequential to speed up inference?
- Why does reducing the attention key dimension d_k hurt performance, and would a more sophisticated compatibility function than dot product be beneficial?

<details><summary>All 39 facts</summary>

- **F1** [method, main] The Transformer is a new simple network architecture based solely on attention mechanisms, dispensing with recurrence and convolutions entirely. *(Abstract, page 1)*
- **F2** [result, main] On the WMT 2014 English-to-German translation task, the model achieves 28.4 BLEU, improving over the existing best results, including ensembles, by over 2 BLEU. *(Abstract, page 1)*
- **F3** [result, main] On the WMT 2014 English-to-French translation task, the model establishes a new single-model state-of-the-art BLEU score of 41.8 after training for 3.5 days on eight GPUs. *(Abstract, page 1)*
- **F4** [result, main] The Transformer generalizes well to other tasks by applying it successfully to English constituency parsing both with large and limited training data. *(Abstract, page 1)*
- **F5** [background, main] Recurrent models inherently preclude parallelization within training examples, which becomes critical at longer sequence lengths, as memory constraints limit batching across examples. *(Section 1, page 2)*
- **F6** [method, main] In the Transformer, the number of operations required to relate signals from two arbitrary input or output positions is reduced to a constant number, albeit at the cost of reduced effective resolution due to averaging attention-weighted positions. *(Section 2, page 2)*
- **F7** [method, main] The Transformer is the first transduction model relying entirely on self-attention to compute representations of its input and output without using sequence-aligned RNNs or convolution. *(Section 2, page 2)*
- **F8** [method, main] The encoder is composed of a stack of N = 6 identical layers, each with a multi-head self-attention mechanism and a position-wise fully connected feed-forward network. *(Section 3.1, page 3)*
- **F9** [method, main] All sub-layers in the model, as well as the embedding layers, produce outputs of dimension d_model = 512. *(Section 3.1, page 3)*
- **F10** [method, main] The decoder is composed of a stack of N = 6 identical layers with an additional third sub-layer performing multi-head attention over the output of the encoder stack. *(Section 3.1, page 3)*
- **F11** [method, main] The decoder self-attention sub-layer is modified to prevent positions from attending to subsequent positions, ensuring predictions for position i depend only on known outputs at positions less than i. *(Section 3.1, page 3)*
- **F12** [method, main] Scaled Dot-Product Attention computes the dot products of the query with all keys, divides each by sqrt(d_k), and applies a softmax function to obtain weights on the values. *(Section 3.2.1, page 4)*
- **F13** [method, main] For large values of d_k, dot products grow large in magnitude, pushing the softmax function into regions where it has extremely small gradients; scaling by 1/sqrt(d_k) counteracts this effect. *(Section 3.2.1, page 4)*
- **F14** [method, main] Multi-head attention linearly projects queries, keys and values h times with different learned linear projections, performs the attention function in parallel on each projected version, then concatenates and projects the results. *(Section 3.2.2, pages 4-5)*
- **F15** [method, main] The model employs h = 8 parallel attention layers (heads), with d_k = d_v = d_model/h = 64 for each head. *(Section 3.2.2, page 5)*
- **F16** [method, main] Multi-head attention allows the model to jointly attend to information from different representation subspaces at different positions; with a single attention head, averaging inhibits this. *(Section 3.2.2, page 5)*
- **F17** [method, main] The position-wise feed-forward network consists of two linear transformations with a ReLU activation in between, with input/output dimensionality d_model = 512 and inner-layer dimensionality d_ff = 2048. *(Section 3.3, page 5)*
- **F18** [method, main] Positional encodings use sine and cosine functions of different frequencies, with wavelengths forming a geometric progression from 2π to 10000·2π. *(Section 3.5, page 6)*
- **F19** [method, main] Sinusoidal positional encoding was chosen because for any fixed offset k, PE_(pos+k) can be represented as a linear function of PE_pos, allowing the model to easily learn to attend by relative positions. *(Section 3.5, page 6)*
- **F20** [result, main] Self-attention layers have complexity O(n²·d) per layer, O(1) sequential operations, and maximum path length O(1), compared to O(n·d²), O(n), and O(n) respectively for recurrent layers. *(Table 1, page 6)*
- **F21** [result, main] Self-attention layers are faster than recurrent layers when the sequence length n is smaller than the representation dimensionality d, which is most often the case with sentence representations used by state-of-the-art models. *(Section 4, page 7)*
- **F22** [setup, main] Training on WMT 2014 English-German used about 4.5 million sentence pairs encoded with byte-pair encoding and a shared source-target vocabulary of about 37000 tokens. *(Section 5.1, page 7)*
- **F23** [setup, main] Training on WMT 2014 English-French used 36M sentences split into a 32000 word-piece vocabulary. *(Section 5.1, page 7)*
- **F24** [setup, main] Models were trained on one machine with 8 NVIDIA P100 GPUs; base models took about 0.4 seconds per step for 100,000 steps (12 hours), while big models took 1.0 second per step for 300,000 steps (3.5 days). *(Section 5.2, page 7)*
- **F25** [setup, main] The Adam optimizer was used with β1 = 0.9, β2 = 0.98, ε = 10^-9, and learning rate varying as d_model^-0.5 · min(step_num^-0.5, step_num · warmup_steps^-1.5) with warmup_steps = 4000. *(Section 5.3, page 7)*
- **F26** [setup, main] Regularization included residual dropout with P_drop = 0.1 for the base model and label smoothing with ε_ls = 0.1, which hurts perplexity but improves accuracy and BLEU score. *(Section 5.4, page 8)*
- **F27** [result, main] The big Transformer model achieves 28.4 BLEU on WMT 2014 English-to-German, outperforming the best previously reported models (including ensembles) by more than 2.0 BLEU, with a training cost of 2.3·10^19 FLOPs. *(Section 6.1 and Table 2, page 8)*
- **F28** [result, main] The big Transformer model achieves 41.8 BLEU on WMT 2014 English-to-French according to the abstract and Table 2. *(Abstract, page 1 and Table 2, page 8)*
- **F29** [result, main] Section 6.1 text states the big model achieves a BLEU score of 41.0 on WMT 2014 English-to-French, which differs from the 41.8 reported in the abstract and Table 2. *(Section 6.1, page 8)*
- **F30** [result, main] The base Transformer model achieves 27.3 BLEU on English-to-German at a training cost of 3.3·10^18 FLOPs, surpassing all previously published models and ensembles at a fraction of their training cost. *(Table 2, page 8)*
- **F31** [result, main] The ConvS2S Ensemble achieves 26.36 BLEU on English-to-German at 7.7·10^19 FLOPs, and the GNMT + RL Ensemble achieves 26.30 BLEU at 1.8·10^20 FLOPs. *(Table 2, page 8)*
- **F32** [result, main] In model variations, single-head attention (h=1) achieves 24.9 BLEU on the development set, 0.9 BLEU worse than the base model's 25.8, while 16 heads achieves 25.8 and 32 heads achieves 25.4. *(Table 3, page 9)*
- **F33** [result, main] Reducing the attention key size d_k to 16 (with h=8) hurts quality to 25.1 BLEU, suggesting that determining compatibility is not easy and a more sophisticated compatibility function than dot product may be beneficial. *(Table 3 rows (B), page 9)*
- **F34** [setup, main] The big model configuration has N=6, d_model=1024, d_ff=4096, h=16, P_drop=0.3, trained for 300K steps, achieving 26.4 BLEU (dev) with 213 million parameters. *(Table 3, page 9)*
- **F35** [result, main] On English constituency parsing, the Transformer (4 layers) achieves 91.3 F1 on WSJ Section 23 when trained only on WSJ (about 40K sentences), and 92.7 F1 in the semi-supervised setting, outperforming all previously reported models except the Recurrent Neural Network Grammar (93.3 F1). *(Table 4, page 10)*
- **F36** [result, main] The Transformer outperforms the Berkeley-Parser even when training only on the WSJ training set of 40K sentences, unlike RNN sequence-to-sequence models. *(Section 6.3, page 10)*
- **F37** [result, main] Learned positional embeddings produced nearly identical results to sinusoidal positional encoding (4.92 PPL and 25.7 BLEU vs 4.92 PPL and 25.8 BLEU on the development set). *(Table 3 row (E), page 9)*
- **F38** [claim, main] The code used to train and evaluate the models is available at https://github.com/tensorflow/tensor2tensor. *(Section 7, page 10)*
- **F39** [result, appendix] Attention visualizations in the appendix show that individual attention heads learn to perform different tasks, with many exhibiting behavior related to syntactic and semantic structure, including long-distance dependencies (e.g., connecting 'making' to 'more difficult') and anaphora resolution. *(Appendix, pages 13-15)*

</details>
