# GitHub and GitHub Pages setup

## Create the repository

1. Create a new empty GitHub repository named `signalsense-traffic-clustering`.
2. In the VS Code terminal at the `project-20` folder, run:

```powershell
git init
git add .
git commit -m "Initial SignalSense clustering project"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/signalsense-traffic-clustering.git
git push -u origin main
```

3. Replace `YOUR-USERNAME` with your GitHub username. GitHub will ask you to sign in when required.

## Publish the dashboard

The included workflow deploys the root `index.html` dashboard through GitHub Pages.

1. Open your repository on GitHub.
2. Go to **Settings > Pages**.
3. Under **Build and deployment**, choose **GitHub Actions**.
4. Push the repository again after any future dashboard changes.
5. GitHub will show the Pages URL under **Actions** or **Settings > Pages**.

## CV wording

Use only the measured synthetic-data result until you replace the fixture with a documented real dataset:

> Built SignalSense, a reproducible unsupervised-learning pipeline that compared K-Means, K-Medoids, hierarchical clustering, GMM, and DBSCAN for traffic-pattern clustering; selected K-Means with k=2 on the synthetic test fixture using silhouette score 0.612 and stability ARI 1.000, with held-out incident validation and an interactive dashboard.

After a real-data experiment, replace “synthetic test fixture” with the real data source and rerun the pipeline before quoting updated values.
