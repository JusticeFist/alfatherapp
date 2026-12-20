package app.hermesandroid.backup

import android.app.backup.BackupAgent
import android.app.backup.BackupDataInput
import android.app.backup.BackupDataOutput
import android.app.backup.BackupManager
import android.app.backup.FullBackupDataOutput
import android.content.Context
import android.content.SharedPreferences
import android.os.ParcelFileDescriptor
import android.util.Log
import app.hermesandroid.net.Store
import kotlinx.serialization.SerializationException
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.booleanOrNull
import kotlinx.serialization.json.contentOrNull
import kotlinx.serialization.json.floatOrNull
import okhttp3.HttpUrl.Companion.toHttpUrlOrNull

private const val ENABLED = "systemBackup"
private const val ENTITY = "safe-settings-v1"
private const val MAX_BYTES = 8192
private val SAFE_KEYS = setOf("haptics", "chatScale", "heroMode", "tint")

internal object SettingsBackup {
    private var settingsListener: SharedPreferences.OnSharedPreferenceChangeListener? = null
    private var dashboardListener: SharedPreferences.OnSharedPreferenceChangeListener? = null

    fun enabled(context: Context) = context.getSharedPreferences("settings", Context.MODE_PRIVATE).getBoolean(ENABLED, false)

    fun setEnabled(context: Context, enabled: Boolean) {
        context.getSharedPreferences("settings", Context.MODE_PRIVATE).edit().putBoolean(ENABLED, enabled).apply()
        BackupManager(context).dataChanged()
    }

    fun watch(context: Context) {
        val settings = context.getSharedPreferences("settings", Context.MODE_PRIVATE)
        val dashboards = context.getSharedPreferences("hermes", Context.MODE_PRIVATE)
        settingsListener = SharedPreferences.OnSharedPreferenceChangeListener { _, key ->
            if (key in SAFE_KEYS && enabled(context)) BackupManager(context).dataChanged()
        }.also(settings::registerOnSharedPreferenceChangeListener)
        dashboardListener = SharedPreferences.OnSharedPreferenceChangeListener { _, key ->
            if (enabled(context) && (key == "active" || key == "${dashboards.getString("active", "")}:url")) {
                BackupManager(context).dataChanged()
            }
        }.also(dashboards::registerOnSharedPreferenceChangeListener)
    }
}

internal object SafeBackup {
    private val tints = setOf("graphite", "ink", "slate", "steel", "pine", "umber", "plum")

    fun cleanUrl(url: String): String? = url.toHttpUrlOrNull()?.newBuilder()
        ?.username("")?.password("")?.query(null)?.fragment(null)?.build()?.toString()

    fun snapshot(store: Store): JsonObject = validated(JsonObject(mapOf(
        "url" to JsonPrimitive(store.baseUrl),
        "haptics" to JsonPrimitive(store.haptics),
        "chatScale" to JsonPrimitive(store.chatScale),
        "heroMode" to JsonPrimitive(store.heroMode),
        "tint" to JsonPrimitive(store.tint),
    )))

    fun validated(input: JsonObject): JsonObject {
        val result = mutableMapOf<String, JsonPrimitive>()
        (input["url"] as? JsonPrimitive)?.takeIf { it.isString }?.contentOrNull
            ?.let(::cleanUrl)?.takeIf { it.length <= 2048 }?.let { result["url"] = JsonPrimitive(it) }
        (input["haptics"] as? JsonPrimitive)?.takeIf { !it.isString }?.booleanOrNull
            ?.let { result["haptics"] = JsonPrimitive(it) }
        (input["chatScale"] as? JsonPrimitive)?.takeIf { !it.isString }?.floatOrNull
            ?.takeIf { it in 0.85f..1.25f }?.let { result["chatScale"] = JsonPrimitive(it) }
        (input["heroMode"] as? JsonPrimitive)?.takeIf { it.isString }?.contentOrNull
            ?.takeIf { it in setOf("art", "flat") }?.let { result["heroMode"] = JsonPrimitive(it) }
        (input["tint"] as? JsonPrimitive)?.takeIf { it.isString }?.contentOrNull
            ?.takeIf { it in tints }?.let { result["tint"] = JsonPrimitive(it) }
        return JsonObject(result)
    }

    fun restore(store: Store, input: JsonObject) {
        val safe = validated(input)
        (safe["haptics"] as? JsonPrimitive)?.booleanOrNull?.let { store.haptics = it }
        (safe["chatScale"] as? JsonPrimitive)?.floatOrNull?.let { store.chatScale = it }
        (safe["heroMode"] as? JsonPrimitive)?.contentOrNull?.let { store.heroMode = it }
        (safe["tint"] as? JsonPrimitive)?.contentOrNull?.let { store.tint = it }
        (safe["url"] as? JsonPrimitive)?.contentOrNull?.let { url ->
            if (store.activeId.isEmpty() && store.dashboards().isEmpty()) {
                store.addDashboard()
                store.baseUrl = url
            }
        }
    }
}

class SettingsBackupAgent : BackupAgent() {
    override fun onBackup(oldState: ParcelFileDescriptor?, data: BackupDataOutput, newState: ParcelFileDescriptor) {
        if (!SettingsBackup.enabled(this)) {
            data.writeEntityHeader(ENTITY, -1)
            return
        }
        val bytes = SafeBackup.snapshot(Store(this)).toString().toByteArray(Charsets.UTF_8)
        data.writeEntityHeader(ENTITY, bytes.size)
        data.writeEntityData(bytes, bytes.size)
    }

    override fun onRestore(data: BackupDataInput, appVersionCode: Int, newState: ParcelFileDescriptor) {
        while (data.readNextHeader()) {
            val size = data.dataSize
            if (data.key != ENTITY || size !in 1..MAX_BYTES) {
                data.skipEntityData()
                continue
            }
            val bytes = ByteArray(size)
            var read = 0
            while (read < size) {
                val count = data.readEntityData(bytes, read, size - read)
                if (count <= 0) throw java.io.IOException("Incomplete settings backup")
                read += count
            }
            val parsed = try {
                Json.parseToJsonElement(bytes.toString(Charsets.UTF_8)) as? JsonObject
            } catch (e: SerializationException) {
                Log.w("SettingsBackup", "Invalid settings backup", e)
                null
            }
            if (parsed == null) {
                Log.w("SettingsBackup", "Settings backup is not an object")
                continue
            }
            SafeBackup.restore(Store(this), parsed)
            SettingsBackup.setEnabled(this, true)
        }
    }

    override fun onFullBackup(data: FullBackupDataOutput) {
        // Full-data and device-transfer backups must never include app files.
    }
}
