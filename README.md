# Shreya Kumari

I build software for machine learning, robotics and real-time systems. I’m especially interested in how a system can explain its output, whether it flags an unusual event or retrieves a passage from a report.

## Selected projects

| Project | What to try | Technologies |
| --- | --- | --- |
| [Highway safety simulation](https://github.com/Artic853/Artic853/tree/main/intelligent-highway-ai) | Select a cut-in scenario and watch the time-to-collision estimate and simulated alerts change. | Python, Gazebo, JavaScript |
| [FinSight](https://github.com/Artic853/finsight) | Ask a question about a sample filing and inspect the retrieved excerpts. | Python, FastAPI, SQLite, BM25 |
| [Semantic cache](https://github.com/Artic853/cdp-semantic-cache) | Compare exact and semantic cache hits on a synthetic customer workload. | Python, Redis, vector search |
| [Tribunal](https://github.com/Artic853/tribunal) | Inspect the evidence and audit trail behind a simulated review decision. | Python, scikit-learn, FastAPI |
| [Matching engine](https://github.com/Artic853/-matching-engine) | Follow the order-book tests for partial fills and FIFO priority. | C++20, CMake |

## Explore the highway simulator

![Simulated highway in the third-person view](https://raw.githubusercontent.com/Artic853/Artic853/main/intelligent-highway-ai/latex_report_template/figures/simulation_third_person.png)

For the three-file demo, download **highway-browser-demo** from a successful [simulation check](https://github.com/Artic853/Artic853/actions/workflows/verify.yml), extract it and open `index.html`. For all source files, download the [project](https://github.com/Artic853/Artic853/tree/main/intelligent-highway-ai) and open `intelligent-highway-ai/index.html` in a browser. Switch between the road, sensor and explanation views. The browser demo uses simulated data and needs no hardware. The [Gazebo setup](https://github.com/Artic853/Artic853/tree/main/intelligent-highway-ai/gazebo_sim) is a separate experiment.
