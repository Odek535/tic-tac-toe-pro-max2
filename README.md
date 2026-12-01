# Tic Tac Toe Pro Max

A Kivy-based Tic Tac Toe game.

## Android APK build

This repository is configured to build an Android debug APK using GitHub Actions and Buildozer.

1. Create a GitHub repository.
2. Upload `main.py`, `buildozer.spec`, and the `.github/workflows/android.yml` file, keeping the folders as shown.
3. Open the repository's **Actions** tab.
4. Run **Build Android APK** using **Run workflow**, or push a commit to the `main` branch.
5. When the workflow succeeds, open the run and download the artifact named `tic-tac-toe-pro-max-apk`.

The first build can take some time because Android build dependencies must be downloaded.
