package app.hermesandroid.push

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNotEquals
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.RuntimeEnvironment
import org.robolectric.annotation.Config
import androidx.core.app.NotificationCompat

class CarNotificationTest {
    private val reply = PushContent(
        type = "response.ready", title = "AllFather", body = "Hello",
        sessionId = "session", storedSessionId = null, profile = "default",
        dashboardId = "dashboard", gatewayId = null, decision = null, thread = null,
    )

    @Test fun routesOnlyChatReplies() {
        assertEquals("session", carSession(reply))
        assertEquals("stored", carSession(reply.copy(storedSessionId = "stored")))
        assertNull(carSession(reply.copy(sessionId = null)))
        assertNull(carSession(reply.copy(sessionId = " ")))
        assertNull(carSession(reply.copy(type = "approval.needed")))
        assertNull(carSession(reply.copy(pulse = true)))
        assertNull(carSession(reply.copy(decision = kotlinx.serialization.json.JsonObject(emptyMap()))))
    }

    @RunWith(RobolectricTestRunner::class)
    @Config(sdk = [35], application = app.hermesandroid.HermesApp::class)
    class CarNotificationRenderingTest {
        @Test fun messageHasVoiceReplyAndReadActions() {
            val context = RuntimeEnvironment.getApplication()
            val push = PushContent("response.ready", "AllFather", "Hello", "session", null, "default",
                "dashboard", null, null, null)
            val notification = buildPushNotification(context, push)
            val style = NotificationCompat.MessagingStyle.extractMessagingStyleFromNotification(notification)
            assertEquals("Hello", style!!.messages.single().text.toString())
            val reply = NotificationCompat.getAction(notification, 0)!!
            assertEquals(NotificationCompat.Action.SEMANTIC_ACTION_REPLY, reply.semanticAction)
            assertNotNull(reply.remoteInputs?.single())
            val read = NotificationCompat.getAction(notification, 1)!!
            assertEquals(NotificationCompat.Action.SEMANTIC_ACTION_MARK_AS_READ, read.semanticAction)
            val updated = buildPushNotification(context, push, "Thanks")
            val messages = NotificationCompat.MessagingStyle.extractMessagingStyleFromNotification(updated)!!.messages
            assertEquals(listOf("Hello", "Thanks"), messages.map { it.text.toString() })
        }

        @Test fun ordinaryNotificationsDoNotBecomeConversations() {
            val context = RuntimeEnvironment.getApplication()
            val push = PushContent("response.ready", "AllFather", "Hello", null, null, null, null, null, null, null)
            assertNull(NotificationCompat.MessagingStyle.extractMessagingStyleFromNotification(buildPushNotification(context, push)))
        }

        @Test fun actionsAreDistinctAcrossProfilesAndGateways() {
            val context = RuntimeEnvironment.getApplication()
            val push = PushContent("response.ready", "AllFather", "Hello", "session", null, "default",
                "dashboard", "gateway", null, "thread")
            fun reply(p: PushContent) = NotificationCompat.getAction(buildPushNotification(context, p), 0)!!.actionIntent
            assertNotEquals(reply(push), reply(push.copy(profile = "other")))
            assertNotEquals(reply(push), reply(push.copy(gatewayId = "other")))
        }
    }
}
