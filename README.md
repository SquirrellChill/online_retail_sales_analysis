## Jupyter Notebook Git Configuration

To prevent unnecessary Git changes when running Jupyter notebooks, this project uses **nbstripout**.

`nbstripout` automatically removes cell outputs and execution counts when notebooks are staged or committed. This helps reduce unnecessary merge conflicts and keeps notebook files clean.

### 1. Install nbstripout

Open your terminal in the project root and run:

```bash
pip install nbstripout
```

### 2. Configure Git

Run:

```bash
nbstripout --install
```

This configures Git to use nbstripout when processing notebook files.

### 3. Verify the Configuration

Run:

```bash
git config --get filter.nbstripout.clean
```

Then check the notebook filter:

```bash
git check-attr filter -- notebooks/sales_trend_analysis.ipynb
```

Expected output:

```text
notebooks/sales_trend_analysis.ipynb: filter: nbstripout
```

### 4. How It Works

- Notebook code cells and Markdown cells are preserved.
- Cell outputs and execution counts are excluded from Git commits.
- Running notebooks locally will not automatically create unnecessary changes from generated outputs.
- Notebook outputs remain available in your local Jupyter environment.

### 5. Important Notes

- Every team member must install and configure nbstripout on their own computer.
- Do not remove the `.gitattributes` configuration from the project.
- Always check `git status` before committing changes.
- Review notebook changes to ensure actual code and Markdown modifications are preserved.

**Note:** This configuration helps reduce unnecessary notebook changes and merge conflicts, but it does not prevent conflicts when multiple members modify the same notebook.