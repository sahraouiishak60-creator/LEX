package com.lex.videoeditor.media

import android.content.Context
import android.media.MediaScannerConnection
import android.net.Uri
import android.os.Environment
import androidx.media3.common.MediaItem
import androidx.media3.transformer.EditedMediaItem
import androidx.media3.transformer.ExportException
import androidx.media3.transformer.ExportResult
import androidx.media3.transformer.Transformer
import java.io.File

class VideoExporter(private val context: Context) {
    fun trim(
        input: Uri,
        startMs: Long,
        endMs: Long,
        onDone: (File) -> Unit,
        onError: (String) -> Unit
    ) {
        if (endMs <= startMs) {
            onError("يجب أن تكون النهاية أكبر من البداية")
            return
        }
        val directory = File(
            context.getExternalFilesDir(Environment.DIRECTORY_MOVIES),
            "LEX"
        ).apply { mkdirs() }
        val output = File(directory, "LEX_${System.currentTimeMillis()}.mp4")
        val mediaItem = MediaItem.Builder()
            .setUri(input)
            .setClippingConfiguration(
                MediaItem.ClippingConfiguration.Builder()
                    .setStartPositionMs(startMs)
                    .setEndPositionMs(endMs)
                    .build()
            )
            .build()

        val transformer = Transformer.Builder(context)
            .addListener(object : Transformer.Listener {
                override fun onCompleted(composition: androidx.media3.transformer.Composition, exportResult: ExportResult) {
                    MediaScannerConnection.scanFile(
                        context, arrayOf(output.absolutePath), arrayOf("video/mp4"), null
                    )
                    onDone(output)
                }

                override fun onError(
                    composition: androidx.media3.transformer.Composition,
                    exportResult: ExportResult,
                    exportException: ExportException
                ) {
                    output.delete()
                    onError(exportException.message ?: "تعذر تصدير الفيديو")
                }
            })
            .build()
        try {
            transformer.start(EditedMediaItem.Builder(mediaItem).build(), output.absolutePath)
        } catch (e: Exception) {
            output.delete()
            onError(e.message ?: "تعذر بدء التصدير")
        }
    }
}
