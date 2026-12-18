# 🌾 AgriSense – Karnataka Smart Agriculture Analytics & AI Decision Support

Karnataka-only. Real data analytics and AI-powered decision support.

## Setup (one time)
1. Install Python 3.10+:
   ```bash
   python -m venv venv
   source venv/bin/activate        # Linux/Mac (Windows: venv\Scripts\activate)
   pip install -r requirements.txt
   ```
2. Copy `.env.example` to `.env` and fill in your Groq key (free at console.groq.com).
3. Put a dataset in `data/raw/` and load it:
   ```bash
   python -m src.load_data data/raw/yourfile.csv --source "Name of official source"
   ```
   (If columns don't match, add names to `COLUMN_MAP` in `src/config.py`.)
4. Train the model:
   ```bash
   python -m src.train_model
   ```
5. Run the web portal:
   ```bash
   ./run.sh
   # Or: streamlit run app/app.py
   ```

## Structure
- `src/` loader, model, chatbot, database handlers · `app/` Streamlit web portal · `data/` local datasets

## Demo (synthetic) data
Generate artificial placeholders for 2000–2025:
```bash
python -m src.generate_data
python -m src.train_model
./run.sh
```
