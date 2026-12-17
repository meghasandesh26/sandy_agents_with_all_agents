AGRIAGENT INDIVIDUAL FILES

1. Extract this folder.
2. Open Anaconda Prompt in this folder.
3. Run: conda create -n agriagent python=3.11 -y
4. Run: conda activate agriagent
5. Run: python -m pip install -r requirements.txt
6. Run: python -m unittest -v test_agriagent.py
7. Run: python agriagent_app.py "What is the current tomato price in Mandya Karnataka?"
8. Open AgriAgent_Individual_Files.ipynb in Jupyter for notebook usage.

Main modules:
config.py, data_sources.py, analytics.py, storage.py, schemes.py,
language.py, intent.py, integration_agents.py, agriagent_app.py.

Notebook cell sets:
colab_cells.py and dashboard_cells.py are drop-in replacement cell sets for
the original Colab dashboard, not ordinary import modules.

The original GP7 Colab export is in reference/ with .py.txt extension because
it contains Colab/IPython magic (for example !mkdir) and is not valid as a
standalone Python module. Its contents are retained for reference.

Run live API queries only with internet access. CEA/NPP data is state-level;
it cannot confirm individual farm feeder supply hours. Market arrivals are a
market-volume proxy, not consumer demand. See README_AGRIAGENT.txt.

Google Colab:
1. Download AgriAgent_All_Individual_Files.zip from the chat.
2. Open AgriAgent_Colab_Run_All_Files.ipynb in Google Colab (or upload the notebook).
3. Run cells from top to bottom and upload the ZIP when prompted.
4. The notebook installs dependencies, runs offline tests, and demonstrates market/electricity questions.
