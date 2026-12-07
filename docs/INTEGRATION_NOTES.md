# ملاحظات الدمج والتوافق

- `MainActivity.kt` الحالي يحتوي على أربعة تبويبات؛ أداة الدمج تستبدل فرع تبويب الصوت رقم 3 فقط.
- أداة الدمج تنشئ نسخة احتياطية مرة واحدة باسم `MainActivity.kt.before-magpie.bak`.
- Manifest الحالي يتضمن INTERNET وACCESS_NETWORK_STATE.
- Gradle الحالي يتضمن OkHttp 4.12.0 وCompose Material 3؛ لا يلزم تعديل dependencies لهذه الإضافة.
- التطبيق يفرض HTTPS، ويرسل Bearer token عند إدخال مفتاح API.
- واجهة HTTP الموثقة تقبل JSON: `model`, `input`, `voice`, `language`, `response_format`.
- اللغة العربية في v2607 مدعومة عبر رموز مثل `ar-MSA`, `ar-AE`, `ar-SA`. الحزمة تختار `ar-MSA` للعربية الفصحى.
- بقية اللغات في واجهة LEX تستخدم رموز اللغة الأساسية `en`, `fr`, `es`.
- WAV يحفظ في مجلد التطبيق الخاص `files/LEX_Audio`.
- لا تتضمن الحزمة أوزان النموذج ولا ملفات NanoCodec/tokenizer.
