# Verity AI

**Explainable scam and phishing detection for English, Roman Urdu and Urdu messages.**

Fake Easypaisa, JazzCash, BISP, NADRA and bank messages reach users in Pakistan every day. Generic spam
filters miss them because they are written in Roman Urdu and borrow trusted local brand names.
Verity AI analyses a message and tells you whether it is safe, suspicious or dangerous, **and shows exactly why**.

## Features

- **Six message classes:** legitimate, prize scam, account phishing, OTP fraud, job scam, investment scam.
- **Explainable:** word-level impact highlighting plus forensic signals (look-alike domains, shortened links, OTP requests, advance-fee demands).
- **Bilingual advice** in English and Roman Urdu.
- **Learns from feedback:** user corrections are merged into the next retrain, and the live model is hot-swapped.
- **Self-monitoring:** usage statistics, drift alert and user-reported error rate.
- **Privacy first:** analysed messages are never stored, only a SHA-256 hash and aggregate counts.
- **Production touches:** REST API with optional API-key auth, CLI, Docker image, CI workflow, integrity-checked model files.

## Quick start

Developed and tested on Python 3.12.

```bash
pip install -r requirements.txt
python -m verity train      # trains and evaluates the model (about 10 seconds)
python -m verity serve      # dashboard at http://localhost:8000, API docs at /docs
```

On Windows you can simply double-click `START.bat`: it installs dependencies, trains on first run and opens the dashboard.

Analyse a message from the command line:

```bash
python -m verity analyze "Aap ka JazzCash account block ho jaye ga http://jazzcash-verify.xyz" --explain
```

### Docker

```bash
docker build -t verity .
docker run -p 8000:8000 -v verity-data:/data verity
```

### Tests

```bash
pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
```

## How it works

```
message -> [TF-IDF word 1-2gram + char 3-5gram] -> Logistic Regression -> ML risk
        -> [forensic signals: URL, brand impersonation, OTP request, fee, urgency] -> weights
        -> noisy-OR fusion -> risk 0-1 -> verdict (safe / suspicious / dangerous)
        -> occlusion explainer (remove each word, measure the change in model confidence)
        -> FastAPI -> dashboard -> SQLite (events, feedback) -> retrain -> hot-swap model
```

| Module | Role |
|---|---|
| `verity/datagen.py` | Template based English / Roman Urdu / Urdu data generator with noise, split **by template** |
| `verity/features.py` | Transparent rule signals, language detection, noisy-OR fusion |
| `verity/model.py` | Training, evaluation, SHA-256 integrity checked model files |
| `verity/engine.py` | Inference, verdicts, word explanations, bilingual advice |
| `verity/store.py` | Privacy preserving SQLite log, feedback, drift statistics |
| `verity/api.py` | REST API and dashboard server |
| `verity/cli.py` | `train`, `retrain`, `analyze`, `serve`, `stats` |
| `docs/build_presentation.py` | Generates the project presentation (needs `docs/requirements.txt`) |

## Machine learning workflow (the six standard steps)

Verity AI follows the standard six-step ML workflow. Run `python -m verity workflow` to see every step
executed and the candidate models compared on the same held-out data.

| Step | What happens here | scikit-learn tool | Code |
|---|---|---|---|
| 1. Get data | A table of 4,000 labelled messages (`text`, `label`, `split`), saved in [`data/verity_messages.csv`](data/verity_messages.csv) | `pandas` | `workflow.step1_get_data`, `datagen.py` |
| 2. Pick X and y | X = message text, y = one of 6 classes | `X, y` | `workflow.step2_pick_x_y` |
| 3. Split | Train and test sets; test messages come from **templates never seen in training** | `train_test_split` + template hold-out | `workflow.step3_split` |
| 4. Scale | Text becomes numbers with TF-IDF (word and character n-grams); `StandardScaler` is compared | `TfidfVectorizer`, `StandardScaler` | `workflow.step4_scale`, `model.build_pipeline` |
| 5. Train | Logistic Regression is trained and compared with KNN and a baseline | `model.fit()` | `workflow.step5_train`, `model.train` |
| 6. Test | Predict on the unseen test set; accuracy, macro-F1, scam precision/recall, confusion matrix | `model.predict()` | `workflow.step6_test` |

Comparison on the held-out templates (from `python -m verity workflow`):

| Model | Features | Accuracy | Macro-F1 | Scam F1 | Mistakes on 295 real-style messages |
|---|---|---|---|---|---|
| Baseline (most frequent class) | TF-IDF | 0.375 | 0.091 | 0.000 | - |
| KNN (k=5, cosine) | TF-IDF | 0.744 | 0.686 | 0.916 | 11 |
| **Logistic Regression (chosen)** | TF-IDF | 0.792 | 0.746 | 0.894 | **0** |
| Logistic Regression | TF-IDF + StandardScaler | 0.814 | 0.779 | 0.896 | 4 |
| Logistic Regression, plain random split | TF-IDF | 1.000 | 1.000 | 1.000 | - |

Reading the table:

- **Logistic Regression beats KNN.** With around 10,000 sparse text features, distance-based voting is weak.
- **StandardScaler looks slightly better on the synthetic test but is worse on real-style messages** (4 mistakes against 0), so it is not used. The choice is made on the hand-written messages because that is what the product will see.
- **A fairness note on the last column.** Logistic Regression was improved while looking at those 295 messages and KNN was not, so 0 against 11 favours Logistic Regression. On the synthetic held-out test Logistic Regression is ahead in accuracy (0.79 against 0.74), while KNN's scam F1 is slightly higher (0.92 against 0.89).
- **The random split score of 1.000 is not trusted.** The same message templates appear on both sides (data leakage). That is why every synthetic number uses the template split.

## API

| Endpoint | Purpose |
|---|---|
| `POST /api/analyze` `{"text": "..."}` | Full analysis with explanation |
| `POST /api/analyze/batch` `{"texts": [...]}` | Up to 100 messages |
| `POST /api/feedback` | Submit the correct label |
| `POST /api/retrain` | Retrain with feedback and hot-swap the live model |
| `POST /api/stats/reset` | Clear usage counters (feedback is kept) |
| `GET /api/stats`, `/api/model`, `/api/health` | Monitoring |

If `VERITY_API_KEY` is set, send it as the `X-API-Key` header (for the dashboard open `/?key=YOUR_KEY`).
Data is stored in `./verity_data` by default, or in the folder given by `VERITY_HOME`.

## Evaluation (please read)

The training data is **synthetic** (generated from templates), so near-perfect scores on a random split
would be meaningless. Two kinds of tests are used instead.

### 1. Synthetic, held-out templates

The test templates are **held out entirely**: the model is tested on wording it has never seen.

| | Scam precision | Scam recall | Scam F1 |
|---|---|---|---|
| ML model only | 1.00 | 0.81 | 0.89 |
| Full system (ML + forensic signals) | 1.00 | 0.99 | 1.00 |

Six-way category accuracy on unseen templates is about 0.79 (OTP fraud and account phishing are confused most often).

### 2. Hand-written, real-style messages

Synthetic scores say little about real messages, so [`verity/realistic.py`](verity/realistic.py) holds **295 hand-written messages**
in the style of real Pakistani SMS and WhatsApp texts, written separately from the training templates. It contains
hard cases on purpose: genuine bank alerts, genuine OTP delivery, a friend asking for the WiFi password, family asking
for money, and scammers using many different wordings. Run `python -m verity realistic` to score it.

| Set | Messages | Correct on the first look (before any fix for it) |
|---|---|---|
| DEV (used while building) | 100 | 84% before the first round of fixes |
| FINAL | 95 | 98% (93 of 95) |
| FINAL2 | 60 | 95% (57 of 60) |
| FINAL3 | 40 | 97.5% (39 of 40) |

**The honest number is about 97% (189 of 195) on the three fresh sets, scored the first time each was seen.**
Every mistake was then analysed and fixed in a general way (more varied training data, rule improvements), after which
the system gets all of them right, in the sense of safe against flagged. That later 100% is *not* an independent
result, because the fixes were made looking at those very messages. A few scams are still given the wrong type
(for example account phishing called OTP fraud) even though they are correctly flagged as dangerous.

**Real-world accuracy will still differ.** New scams appear all the time, and 295 messages is a small sample.
The intended path to production quality is to collect real, human-verified messages through the feedback endpoint
and run `retrain`.

## Roadmap

- Replace TF-IDF with a multilingual transformer (for example XLM-R) behind the same `Engine` interface.
- WhatsApp or Telegram bot, and an Android share-sheet client.
- Report-to-authority integration (PTA 9000, FIA cybercrime).
- Active learning: surface low-confidence messages to reviewers first.

## Authors

Sachal Fayyaz

## License

MIT. See [LICENSE](LICENSE).
