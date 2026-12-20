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
            val notification = buildPushNotification(context, push, verifiedCarBody = "Hello")
            val style = NotificationCompat.MessagingStyle.extractMessagingStyleFromNotification(notification)
            assertEquals("Hello", style!!.messages.single().text.toString())
            val reply = NotificationCompat.getAction(notification, 0)!!
            assertEquals(NotificationCompat.Action.SEMANTIC_ACTION_REPLY, reply.semanticAction)
            assertNotNull(reply.remoteInputs?.single())
            val read = NotificationCompat.getAction(notification, 1)!!
            assertEquals(NotificationCompat.Action.SEMANTIC_ACTION_MARK_AS_READ, read.semanticAction)
            val updated = buildPushNotification(context, push, "Thanks", verifiedCarBody = "Hello")
            val messages = NotificationCompat.MessagingStyle.extractMessagingStyleFromNotification(updated)!!.messages
            assertEquals(listOf("Hello", "Thanks"), messages.map { it.text.toString() })
        }

        @Test fun sessionlessTestPushCanReachWatchWithoutCarActions() {
            val context = RuntimeEnvironment.getApplication()
            val push = PushContent("response.ready", "AllFather", "Hello", null, null, null, null, null, null, null)
            val notification = buildPushNotification(context, push)
            assertEquals(0, notification.flags and android.app.Notification.FLAG_LOCAL_ONLY)
            assertNull(NotificationCompat.MessagingStyle.extractMessagingStyleFromNotification(notification))
            assertEquals(0, NotificationCompat.getActionCount(notification))
        }

        @Test fun chatPreviewCanReachWatchBeforeFullTextIsVerifiedForCar() {
            val context = RuntimeEnvironment.getApplication()
            val push = PushContent("response.ready", "AllFather", "Ran a command", "session", null, "default",
                "dashboard", null, null, null)
            val notification = buildPushNotification(context, push)
            assertNull(NotificationCompat.MessagingStyle.extractMessagingStyleFromNotification(notification))
            assertEquals(0, notification.flags and android.app.Notification.FLAG_LOCAL_ONLY)
            assertEquals("Ran a command", notification.extras.getCharSequence(android.app.Notification.EXTRA_TEXT).toString())
            assertEquals(0, NotificationCompat.getActionCount(notification))
            val verified = buildPushNotification(context, push, verifiedCarBody = "The complete Hermes answer")
            assertEquals(0, verified.flags and android.app.Notification.FLAG_LOCAL_ONLY)
            assertEquals("The complete Hermes answer",
                NotificationCompat.MessagingStyle.extractMessagingStyleFromNotification(verified)!!.messages.single().text.toString())
        }

        @Test fun attentionAndDecisionPushesRemainLocal() {
            val context = RuntimeEnvironment.getApplication()
            val push = PushContent("approval.needed", "AllFather", "Approval", null, null, null, null, null, null, null)
            val decision = kotlinx.serialization.json.JsonObject(emptyMap())
            for (event in listOf(push, push.copy(type = "input.needed"), push.copy(type = "call.requested"),
                push.copy(type = "response.ready", decision = decision))) {
                val flags = buildPushNotification(context, event).flags
                assertEquals(android.app.Notification.FLAG_LOCAL_ONLY, flags and android.app.Notification.FLAG_LOCAL_ONLY)
            }
        }

        @Test fun actionsAreDistinctAcrossProfilesAndGateways() {
            val context = RuntimeEnvironment.getApplication()
            val push = PushContent("response.ready", "AllFather", "Hello", "session", null, "default",
                "dashboard", "gateway", null, "thread")
            fun reply(p: PushContent) = NotificationCompat.getAction(buildPushNotification(context, p, verifiedCarBody = p.body), 0)!!.actionIntent
            assertNotEquals(reply(push), reply(push.copy(profile = "other")))
            assertNotEquals(reply(push), reply(push.copy(gatewayId = "other")))
        }
    }
}
