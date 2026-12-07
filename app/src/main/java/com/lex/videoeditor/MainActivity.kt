package com.lex.videoeditor

import android.content.Intent
import android.net.Uri
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.compose.setContent
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.Delete
import androidx.compose.material.icons.filled.Download
import androidx.compose.material.icons.filled.Movie
import androidx.compose.material.icons.filled.Search
import androidx.compose.material.icons.filled.VolumeUp
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.lex.videoeditor.data.*
import com.lex.videoeditor.media.VideoExporter
import com.lex.videoeditor.voice.VoicePreview
import kotlinx.coroutines.launch
import java.io.File

private val LexYellow = Color(0xFFFFD400)
private val LexBlack = Color(0xFF101010)
private val LexPanel = Color(0xFF1C1C1C)
private val LexWhite = Color(0xFFF5F5F5)

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent { LexApp() }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun LexApp() {
    val context = LocalContext.current
    val store = remember { ProjectStore(context) }
    val repository = remember { CommonsRepository() }
    val exporter = remember { VideoExporter(context) }
    val scope = rememberCoroutineScope()
    var projects by remember { mutableStateOf(store.all()) }
    var projectName by remember { mutableStateOf("") }
    var tab by remember { mutableStateOf(0) }
    var status by remember { mutableStateOf("جاهز") }
    var busy by remember { mutableStateOf(false) }

    var searchText by remember { mutableStateOf("") }
    var kind by remember { mutableStateOf(MediaKind.VIDEO) }
    var assets by remember { mutableStateOf<List<CommonsAsset>>(emptyList()) }
    var selectedVideo by remember { mutableStateOf<Uri?>(null) }
    var startSeconds by remember { mutableStateOf("0") }
    var endSeconds by remember { mutableStateOf("15") }
    var voiceText by remember { mutableStateOf("مرحباً بك في تطبيق ليكس لتحرير الفيديو.") }
    var voiceLanguage by remember { mutableStateOf("العربية الفصحى") }
    var voiceReady by remember { mutableStateOf(false) }
    val voice = remember { VoicePreview(context) { voiceReady = it } }
    DisposableEffect(Unit) { onDispose { voice.close() } }

    val videoPicker = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri != null) {
            try { context.contentResolver.takePersistableUriPermission(uri, Intent.FLAG_GRANT_READ_URI_PERMISSION) } catch (_: Exception) {}
            selectedVideo = uri
            status = "تم اختيار الفيديو. أدخل بداية ونهاية المقطع ثم صدّره."
            tab = 1
        }
    }

    MaterialTheme(
        colorScheme = darkColorScheme(
            primary = LexYellow, onPrimary = LexBlack,
            background = LexBlack, surface = LexPanel, onSurface = LexWhite,
            onBackground = LexWhite, secondary = LexYellow
        )
    ) {
        Scaffold(
            containerColor = LexBlack,
            topBar = {
                TopAppBar(
                    title = {
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            Text("LEX", color = LexYellow, fontWeight = FontWeight.Black, fontSize = 25.sp)
                            Spacer(Modifier.width(10.dp))
                            Text("VIDEO STUDIO", color = LexWhite, fontSize = 12.sp)
                        }
                    },
                    colors = TopAppBarDefaults.topAppBarColors(containerColor = LexBlack)
                )
            },
            bottomBar = {
                NavigationBar(containerColor = LexPanel) {
                    NavigationBarItem(selected = tab == 0, onClick = { tab = 0 }, icon = { Icon(Icons.Default.Movie, null) }, label = { Text("المشاريع") })
                    NavigationBarItem(selected = tab == 1, onClick = { tab = 1 }, icon = { Icon(Icons.Default.Add, null) }, label = { Text("المونتاج") })
                    NavigationBarItem(selected = tab == 2, onClick = { tab = 2 }, icon = { Icon(Icons.Default.Search, null) }, label = { Text("المكتبة") })
                    NavigationBarItem(selected = tab == 3, onClick = { tab = 3 }, icon = { Icon(Icons.Default.VolumeUp, null) }, label = { Text("الصوت") })
                }
            }
        ) { padding ->
            Column(Modifier.fillMaxSize().padding(padding).padding(16.dp)) {
                when (tab) {
                    0 -> {
                        Text("مساحة عملك", color = LexYellow, fontSize = 22.sp, fontWeight = FontWeight.Bold)
                        Text("أنشئ مشروعاً وابدأ بتحرير الفيديو.", color = Color.LightGray)
                        Spacer(Modifier.height(14.dp))
                        OutlinedTextField(
                            value = projectName, onValueChange = { projectName = it },
                            label = { Text("اسم المشروع") }, modifier = Modifier.fillMaxWidth(),
                            singleLine = true
                        )
                        Button(
                            onClick = {
                                val name = projectName.trim()
                                if (name.isNotEmpty()) {
                                    store.add(name); projects = store.all(); projectName = ""
                                }
                            },
                            modifier = Modifier.fillMaxWidth().padding(top = 8.dp),
                            colors = ButtonDefaults.buttonColors(containerColor = LexYellow, contentColor = LexBlack)
                        ) { Icon(Icons.Default.Add, null); Text(" إنشاء مشروع") }
                        Spacer(Modifier.height(20.dp))
                        Text("مشاريعي", fontWeight = FontWeight.Bold, fontSize = 18.sp)
                        LazyColumn(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                            items(projects, key = { it.id }) { project ->
                                Card(colors = CardDefaults.cardColors(containerColor = LexPanel), modifier = Modifier.fillMaxWidth()) {
                                    Row(Modifier.fillMaxWidth().padding(14.dp), verticalAlignment = Alignment.CenterVertically) {
                                        Column(Modifier.weight(1f)) {
                                            Text(project.name, fontWeight = FontWeight.Bold)
                                            Text("مشروع محلي", color = Color.Gray, fontSize = 12.sp)
                                        }
                                        IconButton(onClick = { store.delete(project.id); projects = store.all() }) {
                                            Icon(Icons.Default.Delete, "حذف", tint = Color.LightGray)
                                        }
                                    }
                                }
                            }
                        }
                    }
                    1 -> {
                        Text("محرر الفيديو", color = LexYellow, fontSize = 22.sp, fontWeight = FontWeight.Bold)
                        Text("قص مقطع فيديو وتصديره بصيغة MP4.", color = Color.LightGray)
                        Spacer(Modifier.height(14.dp))
                        Button(
                            onClick = { videoPicker.launch(arrayOf("video/*")) },
                            colors = ButtonDefaults.buttonColors(containerColor = LexYellow, contentColor = LexBlack)
                        ) { Icon(Icons.Default.Movie, null); Text(" اختيار فيديو من الهاتف") }
                        Text(selectedVideo?.lastPathSegment ?: "لم يتم اختيار فيديو", color = Color.LightGray, modifier = Modifier.padding(vertical = 10.dp))
                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            OutlinedTextField(startSeconds, { startSeconds = it }, label = { Text("البداية (ثانية)") }, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Decimal), modifier = Modifier.weight(1f))
                            OutlinedTextField(endSeconds, { endSeconds = it }, label = { Text("النهاية (ثانية)") }, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Decimal), modifier = Modifier.weight(1f))
                        }
                        Button(
                            enabled = selectedVideo != null && !busy,
                            onClick = {
                                val start = (startSeconds.toDoubleOrNull() ?: 0.0).coerceAtLeast(0.0)
                                val end = endSeconds.toDoubleOrNull() ?: 0.0
                                busy = true; status = "جارٍ تجهيز التصدير..."
                                exporter.trim(selectedVideo!!, (start * 1000).toLong(), (end * 1000).toLong(),
                                    onDone = { file -> busy = false; status = "تم التصدير: ${file.absolutePath}" },
                                    onError = { error -> busy = false; status = error }
                                )
                            },
                            modifier = Modifier.fillMaxWidth().padding(top = 12.dp),
                            colors = ButtonDefaults.buttonColors(containerColor = LexYellow, contentColor = LexBlack)
                        ) { Text(if (busy) "جارٍ التصدير..." else "تصدير MP4") }
                        InfoCard("ملاحظة", "هذه النسخة تنفذ قصاً فعلياً للمقطع. لا تحتوي بعد على Timeline متعدد المسارات أو انتقالات أو مزج موسيقى.")
                    }
                    2 -> {
                        Text("مكتبة الوسائط المجانية", color = LexYellow, fontSize = 22.sp, fontWeight = FontWeight.Bold)
                        Text("بحث مباشر في Wikimedia Commons. افحص صفحة كل ملف وشروط ترخيصه قبل النشر.", color = Color.LightGray, fontSize = 12.sp)
                        Spacer(Modifier.height(10.dp))
                        OutlinedTextField(searchText, { searchText = it }, label = { Text("ابحث عن فيديو أو صورة أو صوت") }, modifier = Modifier.fillMaxWidth())
                        Row(horizontalArrangement = Arrangement.spacedBy(6.dp), modifier = Modifier.padding(vertical = 8.dp)) {
                            listOf(MediaKind.VIDEO to "فيديو", MediaKind.IMAGE to "صور", MediaKind.AUDIO to "صوت").forEach { (value, label) ->
                                FilterChip(selected = kind == value, onClick = { kind = value }, label = { Text(label) })
                            }
                        }
                        Button(
                            enabled = !busy,
                            onClick = {
                                scope.launch {
                                    busy = true; status = "جارٍ البحث..."
                                    try { assets = repository.search(searchText, kind); status = "نتائج: ${assets.size}" }
                                    catch (e: Exception) { status = e.message ?: "حدث خطأ" }
                                    busy = false
                                }
                            },
                            colors = ButtonDefaults.buttonColors(containerColor = LexYellow, contentColor = LexBlack)
                        ) { Icon(Icons.Default.Search, null); Text(" بحث") }
                        LazyColumn(verticalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.padding(top = 8.dp)) {
                            items(assets) { asset ->
                                Card(colors = CardDefaults.cardColors(containerColor = LexPanel)) {
                                    Column(Modifier.fillMaxWidth().padding(12.dp)) {
                                        Text(asset.title, fontWeight = FontWeight.Bold)
                                        Text("${asset.mime} • ${asset.license}", color = Color.LightGray, fontSize = 11.sp)
                                        Text("المؤلف: ${asset.author}", color = Color.Gray, fontSize = 11.sp)
                                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                            TextButton(onClick = {
                                                val intent = Intent(Intent.ACTION_VIEW, Uri.parse(asset.pageUrl))
                                                context.startActivity(intent)
                                            }) { Text("صفحة الترخيص") }
                                            TextButton(onClick = {
                                                scope.launch {
                                                    busy = true; status = "جارٍ التنزيل..."
                                                    try {
                                                        val ext = when (asset.kind) { MediaKind.VIDEO -> ".mp4"; MediaKind.IMAGE -> ".img"; MediaKind.AUDIO -> ".audio" }
                                                        val safe = asset.title.replace(Regex("[^A-Za-z0-9._-]"), "_").take(45)
                                                        val file = File(context.getExternalFilesDir("LEX_Media"), safe + ext)
                                                        repository.download(asset, file)
                                                        status = "تم التنزيل إلى: ${file.absolutePath}"
                                                    } catch (e: Exception) { status = e.message ?: "فشل التنزيل" }
                                                    busy = false
                                                }
                                            }) { Icon(Icons.Default.Download, null); Text("تنزيل") }
                                        }
                                    }
                                }
                            }
                        }
                    }
                    3 -> {
                        Text("استوديو الأصوات", color = LexYellow, fontSize = 22.sp, fontWeight = FontWeight.Bold)
                        Text("معاينة النطق باستخدام محرك تحويل النص إلى كلام المثبت على جهازك.", color = Color.LightGray, fontSize = 12.sp)
                        Spacer(Modifier.height(12.dp))
                        var expanded by remember { mutableStateOf(false) }
                        ExposedDropdownMenuBox(expanded = expanded, onExpandedChange = { expanded = !expanded }) {
                            OutlinedTextField(
                                value = voiceLanguage, onValueChange = {}, readOnly = true,
                                label = { Text("اللغة") }, modifier = Modifier.menuAnchor().fillMaxWidth()
                            )
                            ExposedDropdownMenu(expanded = expanded, onDismissRequest = { expanded = false }) {
                                listOf("العربية الفصحى", "English", "Français", "Español").forEach { language ->
                                    DropdownMenuItem(text = { Text(language) }, onClick = { voiceLanguage = language; expanded = false })
                                }
                            }
                        }
                        OutlinedTextField(voiceText, { voiceText = it }, label = { Text("النص المراد نطقه") }, modifier = Modifier.fillMaxWidth().heightIn(min = 130.dp))
                        Button(
                            onClick = {
                                val error = voice.speak(voiceText, voiceLanguage)
                                status = error ?: "يتم تشغيل معاينة الصوت عبر محرك الهاتف."
                            },
                            modifier = Modifier.fillMaxWidth().padding(top = 10.dp),
                            colors = ButtonDefaults.buttonColors(containerColor = LexYellow, contentColor = LexBlack)
                        ) { Icon(Icons.Default.VolumeUp, null); Text(" معاينة الصوت") }
                        Text(if (voiceReady) "محرك النطق جاهز" else "يتم تهيئة محرك النطق أو لم يتوفر بعد", color = Color.Gray, fontSize = 12.sp)
                        InfoCard("بخصوص أصوات الذكاء الاصطناعي", "هذه النسخة تستخدم Android TextToSpeech الموجود في الجهاز، وليست خدمة استنساخ صوت أو توليد AI سحابية. قد تحتاج إلى تثبيت بيانات اللغات من إعدادات تحويل النص إلى كلام.")
                    }
                }
                Spacer(Modifier.height(10.dp))
                Text(status, color = LexYellow, fontSize = 11.sp)
            }
        }
    }
}

@Composable
private fun InfoCard(title: String, body: String) {
    Card(
        colors = CardDefaults.cardColors(containerColor = LexPanel),
        modifier = Modifier.fillMaxWidth().padding(top = 16.dp)
    ) {
        Column(Modifier.padding(12.dp)) {
            Text(title, color = LexYellow, fontWeight = FontWeight.Bold)
            Text(body, color = Color.LightGray, fontSize = 12.sp)
        }
    }
}
