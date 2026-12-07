package com.lex.videoeditor.voice

import android.media.MediaPlayer
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.dp
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.io.File

@Composable
fun MagpieVoiceStudio() {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    val client = remember { MagpieTtsClient() }
    var serverUrl by remember { mutableStateOf("https://") }
    var apiKey by remember { mutableStateOf("") }
    var text by remember { mutableStateOf("مرحباً بك في تطبيق LEX لتحرير الفيديو.") }
    var language by remember { mutableStateOf("ar-MSA") }
    var voice by remember { mutableStateOf("default") }
    var busy by remember { mutableStateOf(false) }
    var message by remember { mutableStateOf("اتصل بخادم NeMo-Speech.cpp خارجي لتوليد الصوت.") }
    var savedFile by remember { mutableStateOf<File?>(null) }
    var player by remember { mutableStateOf<MediaPlayer?>(null) }

    DisposableEffect(Unit) {
        onDispose { try { player?.release() } catch (_: Exception) {} }
    }

    Column(
        Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(bottom = 12.dp),
        verticalArrangement = Arrangement.spacedBy(10.dp)
    ) {
        Text("استوديو الأصوات العصبية", color = MaterialTheme.colorScheme.primary,
            style = MaterialTheme.typography.titleLarge)
        Text(
            "MagpieTTS عبر NeMo-Speech.cpp. يحتاج خادماً خارجياً؛ لا يعمل النموذج على هاتف بذاكرة 2GB.",
            style = MaterialTheme.typography.bodySmall,
            color = MaterialTheme.colorScheme.onSurfaceVariant
        )

        OutlinedTextField(
            value = serverUrl, onValueChange = { serverUrl = it },
            label = { Text("رابط خادم HTTPS") }, singleLine = true,
            modifier = Modifier.fillMaxWidth()
        )
        OutlinedTextField(
            value = apiKey, onValueChange = { apiKey = it },
            label = { Text("مفتاح API (اختياري إذا لم تفعّل المصادقة)") },
            visualTransformation = PasswordVisualTransformation(),
            singleLine = true, modifier = Modifier.fillMaxWidth()
        )

        Text("اللغة", style = MaterialTheme.typography.labelLarge)
        Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
            Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                FilterChip(selected = language == "ar-MSA", onClick = { language = "ar-MSA" }, label = { Text("العربية") })
                FilterChip(selected = language == "en", onClick = { language = "en" }, label = { Text("English") })
            }
            Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                FilterChip(selected = language == "fr", onClick = { language = "fr" }, label = { Text("Français") })
                FilterChip(selected = language == "es", onClick = { language = "es" }, label = { Text("Español") })
            }
        }

        OutlinedTextField(
            value = voice, onValueChange = { voice = it },
            label = { Text("اسم الصوت من الخادم") },
            supportingText = { Text("default يستخدم الصوت الافتراضي المضبوط على الخادم. يمكنك قراءة الأسماء من GET /v1/models.") },
            singleLine = true, modifier = Modifier.fillMaxWidth()
        )
        OutlinedTextField(
            value = text, onValueChange = { text = it },
            label = { Text("النص المراد تحويله إلى كلام") },
            minLines = 4, modifier = Modifier.fillMaxWidth()
        )

        Button(
            enabled = !busy && text.isNotBlank() && serverUrl.startsWith("https://", true),
            modifier = Modifier.fillMaxWidth(),
            onClick = {
                scope.launch {
                    busy = true
                    message = "جارٍ الاتصال وتوليد الصوت..."
                    try {
                        val wav = withContext(Dispatchers.IO) {
                            client.synthesize(serverUrl, apiKey, text, language, voice)
                        }
                        val dir = File(context.filesDir, "LEX_Audio").apply { mkdirs() }
                        val output = File(dir, "magpie_${System.currentTimeMillis()}.wav")
                        withContext(Dispatchers.IO) { output.writeBytes(wav) }
                        savedFile = output
                        message = "تم توليد الصوت وحفظه داخل التطبيق (${wav.size / 1024} KB)."
                    } catch (e: Exception) {
                        message = e.message ?: "تعذر توليد الصوت."
                    } finally {
                        busy = false
                    }
                }
            }
        ) { Text(if (busy) "جارٍ التوليد..." else "توليد الصوت وحفظ WAV") }

        savedFile?.let { file ->
            OutlinedButton(
                modifier = Modifier.fillMaxWidth(),
                onClick = {
                    try {
                        player?.release()
                        player = MediaPlayer().apply {
                            setDataSource(file.absolutePath)
                            setOnPreparedListener { it.start() }
                            setOnCompletionListener { it.release(); player = null }
                            prepareAsync()
                        }
                        message = "جارٍ تشغيل المعاينة..."
                    } catch (e: Exception) {
                        message = "تعذر تشغيل الملف: ${e.message}"
                    }
                }
            ) { Text("تشغيل آخر ملف صوتي") }
            Text("تم حفظ الملف داخل مساحة التطبيق الخاصة.", style = MaterialTheme.typography.bodySmall)
        }

        Text(message, color = MaterialTheme.colorScheme.primary,
            style = MaterialTheme.typography.bodySmall)
    }
}
