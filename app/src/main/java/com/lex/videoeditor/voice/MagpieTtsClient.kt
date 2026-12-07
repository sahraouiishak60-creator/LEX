package com.lex.videoeditor.voice

import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONObject
import java.io.IOException
import java.util.concurrent.TimeUnit

/**
 * Client for the documented NeMo-Speech.cpp HTTP TTS endpoint.
 * POST /v1/audio/speech; response_format=wav.
 */
class MagpieTtsClient {
    private val http = OkHttpClient.Builder()
        .connectTimeout(20, TimeUnit.SECONDS)
        .readTimeout(10, TimeUnit.MINUTES)
        .writeTimeout(30, TimeUnit.SECONDS)
        .callTimeout(11, TimeUnit.MINUTES)
        .build()

    @Throws(IOException::class)
    fun synthesize(
        baseUrl: String,
        apiKey: String,
        text: String,
        language: String,
        voice: String
    ): ByteArray {
        val root = baseUrl.trim().removeSuffix("/")
        require(root.startsWith("https://", ignoreCase = true)) {
            "استخدم عنوان HTTPS آمناً للخادم."
        }
        require(text.isNotBlank()) { "اكتب النص أولاً." }
        require(text.length <= 5000) { "النص طويل جداً؛ الحد الأقصى 5000 حرف." }
        require(language in setOf("ar-MSA", "en", "fr", "es")) {
            "رمز اللغة غير مدعوم في إعدادات LEX الحالية."
        }

        val payload = JSONObject().apply {
            put("model", "default")
            put("input", text)
            put("voice", voice.trim().ifBlank { "default" })
            put("language", language)
            put("response_format", "wav")
        }

        val builder = Request.Builder()
            .url("$root/v1/audio/speech")
            .post(payload.toString().toRequestBody("application/json; charset=utf-8".toMediaType()))
        if (apiKey.isNotBlank()) builder.header("Authorization", "Bearer $apiKey")

        http.newCall(builder.build()).execute().use { response ->
            if (!response.isSuccessful) {
                val detail = response.body?.string()?.take(700).orEmpty()
                throw IOException("خادم الصوت أعاد ${response.code}: $detail")
            }
            val body = response.body ?: throw IOException("استجابة صوت فارغة.")
            val declaredLength = body.contentLength()
            if (declaredLength > 30L * 1024L * 1024L) {
                throw IOException("ملف الصوت أكبر من الحد الآمن البالغ 30 MB.")
            }
            val bytes = body.bytes()
            if (bytes.size < 44 || bytes.size > 30 * 1024 * 1024 ||
                bytes[0] != 'R'.code.toByte() || bytes[1] != 'I'.code.toByte() ||
                bytes[2] != 'F'.code.toByte() || bytes[3] != 'F'.code.toByte()
            ) throw IOException("الخادم لم يُرجع ملف WAV صالحاً أو أن حجمه تجاوز الحد.")
            return bytes
        }
    }
}
