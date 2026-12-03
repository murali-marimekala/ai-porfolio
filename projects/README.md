# Project board

This is the single place to track portfolio projects. Statuses are based on
the files currently in this repository, not a full runtime verification.
None is currently verified complete against the checklist below.

**Current focus: [EdgeGuard](generative-ai/EdgeGuard/).** Keep other projects
in the backlog while its offline detection workflow is evaluated.

## In progress

| Project | Intended use case | Current state / next action |
| --- | --- | --- |
| [EdgeGuard](generative-ai/EdgeGuard/) | Help an analyst prioritize unusual network flows | Local web and CLI workflows for offline CSV training and scoring, tested on synthetic examples. Next: prepare a permitted labeled dataset and evaluate the model on held-out traffic. |

## Backlog

| Project | Intended use case | Current state / next action |
| --- | --- | --- |
| [GenAI](generative-ai/GenAI/) | Chat with multiple model providers | Flask prototype; UI template and dependency manifest are missing. Choose supported providers and make one chat flow reproducible. |
| [HostAI](generative-ai/hostai/) | Local productivity insights | Architecture and roadmap; core implementation is not present. Define a privacy-preserving MVP. |
| [DOCSIS log classifier](generative-ai/LLamatrainbertmodel/) | Classify network log messages | Training and prediction scripts exist; establish dependencies, evaluation, and a repeatable inference workflow. |
| [DeepSeek log anomaly experiment](generative-ai/deepseek_derivatives/) | Explore log anomaly detection | Notebook experiment; define a user workflow and evaluate against representative logs. |
| [MCP projects](generative-ai/mcp_projects/) | MCP-based tools | Placeholder; choose a concrete tool and user problem. |
| [Text classification](machine-learning/TextClassification/) | Categorize text | Tutorial-derived preprocessing; define a classification use case, train and evaluate a model. |
| [ML text classification](machine-learning/ml_text_classification/) | Categorize text | Described workflow but implementation is not present here; decide whether to combine with Text classification. |
| [Sentiment analysis](machine-learning/ml_sentiment_analysis/) | Classify text sentiment | Idea and placeholder; decide whether to combine with IMDB sentiment analysis. |
| [IMDB sentiment analysis](machine-learning/sentiment-analysis-imdb/) | Classify movie-review sentiment | Placeholder; define an evaluation and usable prediction workflow. |
| [Housing price prediction](machine-learning/ml-housing-price-prediction/) | Estimate housing prices | Idea and placeholder; choose a dataset and define appropriate use and limitations. |
| [Digit recognizer](machine-learning/digital_recognizer/) | Recognize handwritten digits | README describes a model but the referenced implementation is missing; build and evaluate a runnable workflow. |
| [Model registry](mlops/model_registry/) | Track experiments and serve models | Supporting modules exist, but an integrated, verified workflow and setup instructions are missing. |
| [Benchmarks](mlops/benchmarks/) | Measure performance of AI workloads | Monitoring utilities and synthetic tests exist; establish a reproducible setup and validate metrics on real workloads. |
| [AI Exploration Hub](learning-tools/AIExplorationHub/) | Help people organize AI learning | Dashboard prototype; referenced assets and notebooks are missing. Restore the minimal learning and progress-tracking flow. |

Related ideas are kept separately for now; consolidate only after deciding which
use case each should serve. Repository support examples and reports are listed
under [learning](../learning/README.md), not presented as finished products.

## Course capstone candidates

These are course notebooks, not verified independent portfolio projects. They
remain in the course to preserve its context and attribution. To develop one
into a standalone project, create its own folder here, credit the source, and
document your own changes and results.

- [Food Vision milestone notebook](../learning/machine-learning/tensorflow-deep-learning/07_food_vision_milestone_project_1.ipynb): food image classification.
- [SkimLit milestone notebook](../learning/machine-learning/tensorflow-deep-learning/09_SkimLit_nlp_milestone_project_2.ipynb): classify sentences in medical abstracts.

## Definition of complete

A project is complete for this portfolio only when its chosen scope:

- [ ] Names a real user, problem, intended outcome, and limitations.
- [ ] Provides a working end-to-end path for that outcome, not only a stub,
      tutorial, or architecture document.
- [ ] Has reproducible setup and usage instructions, dependencies, and a
      representative example or demo.
- [ ] Has relevant automated tests and, for ML, a documented dataset, baseline,
      evaluation method, and measured results appropriate to the use case.
- [ ] Handles expected errors and documents privacy, safety, and operational
      constraints relevant to the project.
- [ ] Credits upstream projects, datasets, and tutorials and distinguishes
      original work from adaptations.

Record evidence and remaining limitations in the project README before marking
it complete. Completion does not imply production readiness.

## Start or resume a project

1. Pick one backlog item and write its user, problem, minimum useful workflow,
   and measurable acceptance criteria in its README.
2. Break that workflow into small steps; note the next concrete action and any
   dependencies or blockers in the board.
3. Implement and test the workflow, using the checklist above.
4. Add a demo, evaluation results, and attribution; update its board status.
5. Only then choose the next project.

For **EdgeGuard**, the next milestone is to prepare and evaluate a labeled
dataset. The current workflow is offline and has only synthetic demo data.

## Add a new project

Create a folder in the relevant `projects/` category with a README describing
the user, problem, proposed MVP, current status, next action, and sources. Add
one row to the backlog; use the completion checklist above when it is selected.
Keep new ideas in the backlog rather than starting several projects at once.
