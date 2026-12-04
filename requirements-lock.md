# Tested package requirements

The project declares minimum supported package versions in `python/requirements.txt`. Install them into a virtual environment with:

```powershell
python -m pip install -r python/requirements.txt
```

The project no longer uses `scikit-learn-extra`, so it remains compatible with current Python 3.14 installations. K-Medoids is implemented in `python/signalsense/pipeline.py` using a PAM-style method and pairwise Euclidean distances.
