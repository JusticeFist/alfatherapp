package app.hermesandroid.backup

import android.content.Context
import android.app.Application
import app.hermesandroid.net.Store
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.RuntimeEnvironment
import org.robolectric.annotation.Config

@RunWith(RobolectricTestRunner::class)
@Config(sdk = [29], application = Application::class)
class SettingsBackupTest {
    private lateinit var context: Context
    private lateinit var store: Store

    @Before
    fun setup() {
        context = RuntimeEnvironment.getApplication()
        context.getSharedPreferences("hermes", Context.MODE_PRIVATE).edit().clear().commit()
        context.getSharedPreferences("settings", Context.MODE_PRIVATE).edit().clear().commit()
        store = Store(context, encrypted = false)
    }

    private fun json(text: String) = Json.parseToJsonElement(text) as JsonObject

    @Test
    fun snapshotOnlyIncludesSafeValuesAndSanitizedActiveAddress() {
        store.addDashboard()
        store.baseUrl = "https://user:password@example.com:8443/path?token=secret#fragment"
        store.username = "user"
        store.password = "password"
        store.cookies = "cookie"
        store.oauthTokens = "oauth"
        store.cfAccess = "proxysecret"
        store.customHeaders = "Authorization: secret"
        store.push = "pushsecret"
        store.setShare("phone", "sharesecret")
        store.portrait = "/private/portrait"
        store.haptics = false
        val snapshot = SafeBackup.snapshot(store)
        assertEquals(setOf("url", "haptics", "chatScale", "heroMode", "tint"), snapshot.keys)
        assertEquals("https://example.com:8443/path", snapshot["url"].toString().trim('"'))
        assertFalse(snapshot.toString().contains("secret"))
        assertFalse(snapshot.toString().contains("password"))
        assertFalse(snapshot.toString().contains("user"))
    }

    @Test
    fun restoreFiltersInvalidAndUnknownDataAndCreatesOnlyAnUnsignedDashboard() {
        SafeBackup.restore(store, json("""{
            "url":"https://name:password@example.com/path?token=x#secret",
            "haptics":false,"chatScale":1.12,"heroMode":"picture","tint":"plum",
            "username":"name","password":"password","cookies":"secret","push":"secret"
        }"""))
        assertEquals("https://example.com/path", store.baseUrl)
        assertFalse(store.haptics)
        assertEquals(1.12f, store.chatScale, 0.001f)
        assertEquals("art", store.heroMode)
        assertEquals("plum", store.tint)
        assertFalse(store.hasCredentials)
        assertEquals("", store.username)
        assertEquals("", store.password)
        assertEquals("", store.cookies)
        assertEquals("", store.push)
        assertEquals(1, store.dashboards().size)
    }

    @Test
    fun restoreDoesNotReplaceExistingDashboardAndRejectsBadTypes() {
        store.addDashboard()
        store.baseUrl = "https://existing.example"
        store.username = "existing"
        store.password = "secret"
        SafeBackup.restore(store, json("""{"url":"https://other.example","haptics":"false","chatScale":9,"tint":"unknown"}"""))
        assertEquals("https://existing.example", store.baseUrl)
        assertEquals("existing", store.username)
        assertEquals("secret", store.password)
        assertTrue(store.haptics)
        assertEquals(1f, store.chatScale, 0.001f)
        assertEquals("graphite", store.tint)
    }
}
