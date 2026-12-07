# معمارية LEX المقترحة

## مسار AI Auto Edit
1. Android يرسل prompt ومقاس الفيديو والمدة واللغة إلى `/plan`.
2. Planner ينتج خطة مشاهد منظمة.
3. Media Engine يبحث عن أصول مناسبة ويعيد بيانات المصدر والترخيص.
4. TTS Provider ينشئ ملف WAV عند توفر خادم صوت متوافق.
5. Render Engine يركب المقاطع والصوت والموسيقى والترجمة.
6. Android يعرض النتيجة ثم يسمح بإجراء تعديلات يدوية.

## Manual Edit
يجب أن يبقى المشروع قابلاً للتحرير كبيانات Timeline مستقلة عن عملية التصدير. لا ينبغي أن يكون ملف MP4 هو مصدر المشروع الوحيد. كل clip يحتاج asset_id وtrack وstart وduration وtrim_in وtrim_out وeffects.

## الخدمات القادمة
- PostgreSQL أو SQLite للبيانات الوصفية.
- Redis + worker queue للمهام الطويلة.
- تخزين ملفات S3-compatible أو volume دائم.
- مزود موسيقى ببيانات ترخيص واضحة.
- Subtitle alignment وSRT/VTT.
- Timeline API وربط Android.
- مصادقة المستخدمين وحدود الاستخدام.
