package com.lex.videoeditor.voice

import android.content.Context
import android.speech.tts.TextToSpeech
import java.util.Locale

class VoicePreview(context: Context, private val onReady: (Boolean) -> Unit) {
    private var engine: TextToSpeech? = null
    @Volatile private var ready = false

    init {
        engine = TextToSpeech(context.applicationContext) { status ->
            ready = status == TextToSpeech.SUCCESS
            onReady(ready)
        }
    }

    fun speak(text: String, language: String): String? {
        if (!ready) return "محرك النطق في الهاتف لم يصبح جاهزاً بعد"
        val locale = when (language) {
            "العربية الفصحى" -> Locale("ar")
            "English" -> Locale.US
            "Français" -> Locale.FRANCE
            "Español" -> Locale("es", "ES")
            else -> Locale.US
        }
        val result = engine?.setLanguage(locale) ?: TextToSpeech.LANG_NOT_SUPPORTED
        if (result == TextToSpeech.LANG_MISSING_DATA || result == TextToSpeech.LANG_NOT_SUPPORTED) {
            return "اللغة أو الصوت غير مثبت في محرك تحويل النص إلى كلام على هاتفك"
        }
        engine?.speak(text, TextToSpeech.QUEUE_FLUSH, null, "LEX_PREVIEW")
        return null
    }

    fun stop() { engine?.stop() }
    fun close() { engine?.stop(); engine?.shutdown(); engine = null }
}
