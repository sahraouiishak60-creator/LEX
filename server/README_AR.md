# تشغيل خادم MagpieTTS لـ LEX

## ملاحظات مهمة
- Redmi 9A بذاكرة 2GB لا يشغّل هذا النموذج محلياً.
- يلزم Linux 64-bit وجهاز/خادم منفصل، ويفضل GPU متوافق للأداء.
- لا يوجد في هذه الحزمة استضافة مجانية أو API key جاهز.
- لا تعرض HTTP غير المشفر على الإنترنت. استخدم HTTPS عبر reverse proxy أو TLS مفعّل في بناء الخادم.

## تثبيت NeMo-Speech.cpp
اتبع دليل التثبيت الرسمي:
https://github.com/NVIDIA/NeMo-Speech.cpp/blob/main/docs/install.md

بعد تثبيت نسخة تتضمن HTTP وTTS، نزّل مجموعة النموذج الرسمية:
```bash
nemo-speech pull magpie
```

وفق دليل المشروع، تتكون مجموعة TTS من:
- `models/magpie-tts/magpie.gguf` — مولّد رموز Magpie.
- `models/magpie-tts/extracted` — ملفات tokenizer المستخرجة من checkpoint `.nemo`.
- `models/nano-codec/nemo_nano_codec_22khz_1.89kbps_21.5fps.decoder.f16.gguf` — مفكك NanoCodec.

## تشغيل محلي آمن للاختبار
على الجهاز الذي يشغّل الخادم:
```bash
export NEMO_SPEECH_HTTP_API_KEY='ضع_سراً_طويلاً_هنا'

nemo-speech serve \
  --tts-model models/magpie-tts/magpie.gguf \
  --codec-model models/nano-codec/nemo_nano_codec_22khz_1.89kbps_21.5fps.decoder.f16.gguf \
  --tokenizer-dir models/magpie-tts/extracted \
  --host 127.0.0.1 --port 8080
```

متغير البيئة `NEMO_SPEECH_HTTP_API_KEY` هو الخيار المفضل لتجنب وضع السر في سجل أوامر shell. يمكن أيضاً استخدام `--api-key` وفق دليل الخادم.

تحقق من الجاهزية وقائمة النماذج:
```bash
curl http://127.0.0.1:8080/ready
curl -H "Authorization: Bearer $NEMO_SPEECH_HTTP_API_KEY" \
  http://127.0.0.1:8080/v1/models
```

## اختبار توليد WAV
```bash
curl -X POST http://127.0.0.1:8080/v1/audio/speech \
  -H "Authorization: Bearer $NEMO_SPEECH_HTTP_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"model":"default","voice":"default","input":"مرحبا بك في ليكس","language":"ar-MSA","response_format":"wav"}' \
  --output lex-test.wav
```

## ربط تطبيق LEX
- Server URL: عنوان HTTPS العام للخادم، مثال `https://tts.example.com`.
- API Key: المفتاح الذي ضبطته على الخادم.
- اللغة: `ar-MSA`, `en`, `fr`, `es`.
- Voice: `default` لاستخدام الصوت الافتراضي المضبوط على الخادم، أو اسم يظهر في `GET /v1/models`.

للوصول البعيد، اجعل الخادم يستمع محلياً على `127.0.0.1` واجعل reverse proxy موثوقاً ينهي TLS ويمرر الطلبات إليه. إذا أردت تشغيل TLS داخل NeMo-Speech.cpp مباشرة، يجب أن يكون البناء قد فُعّل فيه `NEMO_SPEECH_HTTP_TLS=ON` مع `--tls-cert` و`--tls-key`.

## الأمان والتكلفة
- لا تضع مفتاحاً حقيقياً في GitHub أو APK.
- لا تفتح الخدمة العامة دون TLS ومصادقة وحدود للطلبات.
- ضع حدوداً لحجم النص وعدد الطلبات ومراقبة موارد الخادم.
- `GET /v1/models` يعرض الأصوات المتاحة؛ لا تفترض أسماء أصوات غير موجودة في الاستجابة.
