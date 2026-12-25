# 📚 المساعد الذكي الموثق للمستندات (Grounded Document QA Assistant)

مشروع معالجة لغة طبيعية (NLP) متكامل من الصفر لبناء مساعد ذكي يقرأ ملفات **PDF** و **Word (.docx)** و **PowerPoint (.pptx)** (مثل لوائح الشركات، الكتب والمحاضرات الجامعية، والأنظمة والقوانين) ويجيب على أسئلة المستخدمين بدقة **من واقع الملفات فقط دون تأليف أو هلوسة**، مع توثيق كامل للمصدر والصفحة/الشريحة.

## المعمارية الهندسية (Architecture)

1. **استخراج وتنظيف النصوص (`src/parsers.py`, `src/text_processing.py`)**:
   - قراءة النصوص والجداول من `PDF` (عبر `PyMuPDF` + `pdfplumber`)، و`DOCX` (الفقرات والعناوين والجداول)، و`PPTX` (الشرائح والجداول وملاحظات المحاضر).
   - معالجة النصوص العربية (`NFKC` لتوحيد أشكال الحروف، تطبيع الألف والتاء المربوطة للبحث، تحويل الأرقام الهندية، وتجذيع خفيف للبحث المعجمي).
   - تقطيع ذكي يحافظ على حدود الجمل والمواد القانونية (`Chunking with Overlap & Metadata`).

2. **الاسترجاع الهجين وإعادة الترتيب (`src/retriever.py`)**:
   - **BM25 Lexical Search** للبحث الدقيق عن أرقام المواد والمصطلحات.
   - **Dense Semantic Search** عبر نموذج `intfloat/multilingual-e5-small` وفهرس `FAISS`.
   - دمج النتائج بخوارزمية **Reciprocal Rank Fusion (RRF)**.
   - إعادة ترتيب أدق النتائج عبر **Cross-Encoder** (`mmarco-mMiniLMv2-L12-H384-v1`).

3. **التدريب والضبط الدقيق (`src/trainer.py`)**:
   - تدريب نموذج الاسترجاع الدلالي (Fine-tuning Bi-Encoder) باستخدام `MultipleNegativesRankingLoss` مع مقارنة قبل/بعد بمقاييس `Recall@K` و `MRR@5` و `NDCG@5`.
   - تدريب بوابة منع الهلوسة (**No-Hallucination Abstention Gate**) باستخدام `Calibrated Logistic Regression` على 7 إشارات استرجاعية للتمييز بين الأسئلة الموثقة والأسئلة خارج النطاق.

4. **محرك الإجابة الموثقة والتلخيص والتصدير (`src/qa_engine.py`, `src/summarizer.py`, `src/exporter.py`)**:
   - استخراج الإجابة الدقيقة + اقتباس الجمل المرجعية حرفياً + التحقق من تطابق الأرقام.
   - رفض الإجابة بشكل صريح ومهذب إذا لم تتوفر معلومة موثقة في الملفات.
   - تحليل وتلخيص أي ملف مرفوع وتوليد أسئلة مقترحة جاهزة من محتواه وتصدير التقرير بصيغتي `Word (.docx)` و`PDF`.

## دفاتر جوبيتر (Jupyter Notebooks)

ابدأ بتشغيل الدفاتر بالترتيب داخل البيئة `doc_qa_env`:
1. `notebooks/01_data_ingestion_and_arabic_nlp.ipynb` — قراءة الملفات ومعالجة اللغة العربية والتحليل الاستكشافي (EDA).
2. `notebooks/02_hybrid_retrieval_and_indexing.ipynb` — بناء فهرس `BM25` و `FAISS` واختبار الاسترجاع الهجين.
3. `notebooks/03_model_training_and_finetuning.ipynb` — تدريب نموذج الاسترجاع الدلالي وبوابة منع الهلوسة مع الرسوم البيانية.
4. `notebooks/04_grounded_qa_and_evaluation.ipynb` — تقييم نظام الإجابة الموثقة ومعدل منع الهلوسة.
5. `notebooks/05_interactive_assistant.ipynb` — واجهة تفاعلية داخل Jupyter لطرح الأسئلة على ملفاتك!

## تشغيل المشروع محلياً (بعد الاستنساخ من GitHub)

```bash
conda create -n doc_qa_env python=3.11 -y
conda activate doc_qa_env
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
python scripts/download_models.py
streamlit run app.py
```

أو شغّل الاختصارات المباشرة في ويندوز:
- `Start_Assistant_UI.bat` (تشغيل الواجهة بدون إنترنت)
- `Start_JupyterLab.bat` (تشغيل JupyterLab)
