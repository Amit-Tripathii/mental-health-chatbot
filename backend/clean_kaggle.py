import pandas as pd

# Load original Kaggle dataset
df = pd.read_csv("data/dataset.csv")

# Show original columns (for your info)
print("Original columns:", df.columns.tolist())

# Pick only the useful columns
# We'll prefer 'patterns' if available, otherwise use 'patterns__'
if 'patterns' in df.columns:
    pattern_col = 'patterns'
elif 'patterns__' in df.columns:
    pattern_col = 'patterns__'
else:
    pattern_col = df.columns[1]  # fallback

# Prefer 'responses' or 'response'
if 'responses' in df.columns:
    response_col = 'responses'
elif 'response' in df.columns:
    response_col = 'response'
else:
    response_col = df.columns[-1]

# Create a clean DataFrame
clean_df = df[['tag', pattern_col, response_col]].copy()
clean_df.columns = ['tag', 'patterns', 'responses']

# Drop any empty rows
clean_df = clean_df.dropna(subset=['tag', 'patterns', 'responses'])

# Remove duplicates
clean_df = clean_df.drop_duplicates()

# Save the clean dataset
clean_df.to_csv("data/dataset.csv", index=False)
print("✅ Cleaned dataset saved to data/dataset.csv")
print("Rows:", len(clean_df))
