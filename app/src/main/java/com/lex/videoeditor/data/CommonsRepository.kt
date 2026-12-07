package com.lex.videoeditor.data

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import okhttp3.OkHttpClient
import okhttp3.Request
import org.json.JSONObject
import java.net.URLEncoder
import java.util.concurrent.TimeUnit

enum class MediaKind { IMAGE, VIDEO, AUDIO }

data class CommonsAsset(
    val title: String,
    val pageUrl: String,
    val mediaUrl: String,
    val mime: String,
    val license: String,
    val author: String,
    val kind: MediaKind
)

class CommonsRepository {
    private val client = OkHttpClient.Builder()
        .callTimeout(35, TimeUnit.SECONDS)
        .connectTimeout(15, TimeUnit.SECONDS)
        .build()

    suspend fun search(query: String, kind: MediaKind): List<CommonsAsset> = withContext(Dispatchers.IO) {
        require(query.isNotBlank()) { "اكتب عبارة للبحث أولاً" }
        val encoded = URLEncoder.encode(query.trim(), "UTF-8")
        val api = "https://commons.wikimedia.org/w/api.php?action=query&format=json&generator=search&gsrnamespace=6&gsrlimit=30&gsrsearch=$encoded&prop=imageinfo&iiprop=url%7Cmime%7Cextmetadata"
        val request = Request.Builder().url(api)
            .header("User-Agent", "LEX-Android/0.1 (media discovery; contact: user)")
            .build()
        client.newCall(request).execute().use { response ->
            if (!response.isSuccessful) error("فشل البحث: HTTP ${response.code}")
            val json = JSONObject(response.body?.string() ?: "{}")
            val pages = json.optJSONObject("query")?.optJSONObject("pages") ?: return@withContext emptyList()
            val result = mutableListOf<CommonsAsset>()
            val keys = pages.keys()
            while (keys.hasNext()) {
                val page = pages.getJSONObject(keys.next())
                val info = page.optJSONArray("imageinfo")?.optJSONObject(0) ?: continue
                val mime = info.optString("mime")
                val url = info.optString("url")
                if (url.isBlank()) continue
                val actualKind = when {
                    mime.startsWith("image/") -> MediaKind.IMAGE
                    mime.startsWith("video/") -> MediaKind.VIDEO
                    mime.startsWith("audio/") -> MediaKind.AUDIO
                    else -> continue
                }
                if (actualKind != kind) continue
                val meta = info.optJSONObject("extmetadata") ?: JSONObject()
                fun metaValue(key: String): String =
                    meta.optJSONObject(key)?.optString("value", "")?.replace(Regex("<[^>]*>"), "")?.trim().orEmpty()
                val title = page.optString("title").removePrefix("File:")
                result += CommonsAsset(
                    title = title,
                    pageUrl = "https://commons.wikimedia.org/wiki/${URLEncoder.encode(page.optString("title").replace(' ', '_'), "UTF-8")}",
                    mediaUrl = url,
                    mime = mime,
                    license = metaValue("LicenseShortName").ifBlank { "راجع صفحة الملف لمعرفة الترخيص" },
                    author = metaValue("Artist").ifBlank { "غير محدد" },
                    kind = actualKind
                )
            }
            result
        }
    }

    suspend fun download(asset: CommonsAsset, destination: java.io.File): java.io.File = withContext(Dispatchers.IO) {
        destination.parentFile?.mkdirs()
        val request = Request.Builder().url(asset.mediaUrl)
            .header("User-Agent", "LEX-Android/0.1")
            .build()
        client.newCall(request).execute().use { response ->
            if (!response.isSuccessful) error("فشل التنزيل: HTTP ${response.code}")
            val body = response.body ?: error("الملف فارغ")
            body.byteStream().use { input ->
                destination.outputStream().use { output -> input.copyTo(output) }
            }
        }
        destination
    }
}
