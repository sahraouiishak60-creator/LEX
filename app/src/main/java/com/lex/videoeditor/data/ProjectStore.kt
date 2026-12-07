package com.lex.videoeditor.data

import android.content.Context
import org.json.JSONArray
import org.json.JSONObject

data class LexProject(val id: Long, val name: String, val createdAt: Long)

class ProjectStore(context: Context) {
    private val prefs = context.getSharedPreferences("lex_projects", Context.MODE_PRIVATE)

    fun all(): List<LexProject> {
        val array = JSONArray(prefs.getString("items", "[]"))
        return buildList {
            for (i in 0 until array.length()) {
                val item = array.optJSONObject(i) ?: continue
                add(LexProject(item.optLong("id"), item.optString("name"), item.optLong("createdAt")))
            }
        }.sortedByDescending { it.createdAt }
    }

    fun add(name: String): LexProject {
        val project = LexProject(System.currentTimeMillis(), name, System.currentTimeMillis())
        val items = all().toMutableList().apply { add(project) }
        save(items)
        return project
    }

    fun delete(id: Long) = save(all().filterNot { it.id == id })

    private fun save(projects: List<LexProject>) {
        val array = JSONArray()
        projects.forEach {
            array.put(JSONObject().put("id", it.id).put("name", it.name).put("createdAt", it.createdAt))
        }
        prefs.edit().putString("items", array.toString()).apply()
    }
}
