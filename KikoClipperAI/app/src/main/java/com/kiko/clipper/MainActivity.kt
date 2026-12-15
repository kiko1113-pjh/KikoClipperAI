package com.kiko.clipper

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.AutoAwesome
import androidx.compose.material.icons.filled.Link
import androidx.compose.material.icons.filled.Movie
import androidx.compose.material.icons.filled.Subtitles
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONObject
import java.util.concurrent.TimeUnit

private val Navy = Color(0xFF071426)
private val Panel = Color(0xFF10243D)
private val Blue = Color(0xFF3185FF)
private val Muted = Color(0xFF9BB0CA)

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent { MaterialTheme(colorScheme = darkColorScheme(primary = Blue, background = Navy, surface = Panel)) { KikoHome() } }
    }
}

@Composable
private fun KikoHome() {
    val scope = rememberCoroutineScope()
    var youtubeUrl by remember { mutableStateOf("") }
    var duration by remember { mutableIntStateOf(60) }
    var ratio by remember { mutableStateOf("9:16") }
    var subtitle by remember { mutableStateOf(true) }
    var status by remember { mutableStateOf("Tempel tautan video YouTube untuk memulai.") }
    var videoTitle by remember { mutableStateOf("") }
    var busy by remember { mutableStateOf(false) }
    val validUrl = isYouTubeUrl(youtubeUrl)

    Surface(modifier = Modifier.fillMaxSize(), color = Navy) {
        Column(Modifier.verticalScroll(rememberScrollState()).padding(20.dp), verticalArrangement = Arrangement.spacedBy(18.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Box(Modifier.size(48.dp).clip(RoundedCornerShape(15.dp)).background(Blue), contentAlignment = Alignment.Center) {
                    Icon(Icons.Default.Movie, null, tint = Color.White, modifier = Modifier.size(28.dp))
                }
                Spacer(Modifier.width(12.dp))
                Column(Modifier.weight(1f)) {
                    Text("KIKO CLIPPER AI", color = Color.White, fontWeight = FontWeight.Black, fontSize = 20.sp)
                    Text("TURN LONG VIDEOS INTO SHORTS", color = Muted, fontSize = 10.sp, letterSpacing = 1.2.sp)
                }
                Surface(color = Color(0xFF123B35), shape = RoundedCornerShape(30.dp)) {
                    Text("AI ONLINE", color = Color(0xFF65E6B3), modifier = Modifier.padding(horizontal = 10.dp, vertical = 6.dp), fontSize = 10.sp, fontWeight = FontWeight.Bold)
                }
            }

            Column(Modifier.fillMaxWidth().clip(RoundedCornerShape(24.dp)).background(Panel).padding(20.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                Text("Jadikan video YouTube klip pendek", color = Color.White, fontSize = 23.sp, fontWeight = FontWeight.Bold)
                Text("Tempel tautan YouTube untuk memeriksa video. Pemotongan otomatis akan aktif setelah sumber media yang sah terhubung ke server.", color = Muted, fontSize = 13.sp, lineHeight = 19.sp)
                OutlinedTextField(
                    value = youtubeUrl,
                    onValueChange = { youtubeUrl = it.trim(); videoTitle = "" },
                    modifier = Modifier.fillMaxWidth(),
                    placeholder = { Text("Tempel link YouTube di sini", color = Muted) },
                    leadingIcon = { Icon(Icons.Default.Link, null, tint = Blue) },
                    singleLine = true,
                    shape = RoundedCornerShape(14.dp),
                    colors = OutlinedTextFieldDefaults.colors(
                        focusedTextColor = Color.White, unfocusedTextColor = Color.White,
                        focusedBorderColor = Blue, unfocusedBorderColor = Color(0xFF35506E),
                        cursorColor = Blue, focusedContainerColor = Navy, unfocusedContainerColor = Navy
                    )
                )
                if (youtubeUrl.isNotBlank() && !validUrl) {
                    Text("Masukkan tautan YouTube yang valid (youtube.com atau youtu.be).", color = Color(0xFFFFB4AB), fontSize = 11.sp)
                }
                if (videoTitle.isNotBlank()) Text("Video: $videoTitle", color = Color(0xFF80DDB5), fontSize = 12.sp)
            }

            Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                Text("DURASI MAKSIMAL SETIAP KLIP", color = Color.White, fontWeight = FontWeight.Bold, fontSize = 13.sp)
                Text("$duration detik", color = Blue, fontSize = 28.sp, fontWeight = FontWeight.Bold)
                listOf(listOf(15, 30, 45), listOf(60, 90, 120)).forEach { values ->
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        values.forEach { value ->
                            val selected = duration == value
                            Surface(color = if (selected) Blue.copy(alpha = .2f) else Panel, shape = RoundedCornerShape(10.dp), modifier = Modifier.weight(1f).border(1.dp, if (selected) Blue else Panel, RoundedCornerShape(10.dp)).clickable { duration = value }) {
                                Text("${value}s", color = if (selected) Color.White else Muted, modifier = Modifier.padding(vertical = 12.dp), textAlign = TextAlign.Center, fontSize = 12.sp, fontWeight = if (selected) FontWeight.Bold else FontWeight.Normal)
                            }
                        }
                    }
                }
            }

            Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                Text("FORMAT VIDEO", color = Color.White, fontWeight = FontWeight.Bold, fontSize = 13.sp)
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    listOf("9:16", "16:9", "1:1").forEach { item ->
                        val selected = ratio == item
                        Surface(color = if (selected) Blue.copy(alpha = .2f) else Panel, shape = RoundedCornerShape(12.dp), modifier = Modifier.weight(1f).border(1.dp, if (selected) Blue else Panel, RoundedCornerShape(12.dp)).clickable { ratio = item }) {
                            Text(item, color = if (selected) Color.White else Muted, modifier = Modifier.padding(vertical = 13.dp), textAlign = TextAlign.Center, fontWeight = FontWeight.Bold)
                        }
                    }
                }
            }

            Surface(color = Panel, shape = RoundedCornerShape(16.dp)) {
                Row(Modifier.fillMaxWidth().clickable { subtitle = !subtitle }.padding(16.dp), verticalAlignment = Alignment.CenterVertically) {
                    Icon(Icons.Default.Subtitles, null, tint = Blue)
                    Spacer(Modifier.width(12.dp))
                    Column(Modifier.weight(1f)) {
                        Text("Subtitle otomatis", color = Color.White, fontWeight = FontWeight.SemiBold)
                        Text("Bahasa Indonesia", color = Muted, fontSize = 11.sp)
                    }
                    Switch(checked = subtitle, onCheckedChange = { subtitle = it })
                }
            }

            Button(onClick = {
                if (!validUrl) { status = "Tempel tautan YouTube yang valid terlebih dahulu."; return@Button }
                busy = true
                status = "Memeriksa tautan YouTube…"
                scope.launch {
                    val result = withContext(Dispatchers.IO) { inspectYouTube(youtubeUrl, duration, ratio, subtitle) }
                    videoTitle = result.first
                    status = result.second
                    busy = false
                }
            }, enabled = validUrl && !busy, modifier = Modifier.fillMaxWidth().height(56.dp), shape = RoundedCornerShape(16.dp)) {
                if (busy) CircularProgressIndicator(Modifier.size(20.dp), color = Color.White, strokeWidth = 2.dp)
                else { Icon(Icons.Default.AutoAwesome, null); Spacer(Modifier.width(8.dp)); Text("CEK TAUTAN YOUTUBE", fontWeight = FontWeight.Bold) }
            }
            Text(status, color = Muted, fontSize = 12.sp, lineHeight = 17.sp)
            Text("Gunakan video milik sendiri atau video yang izinnya kamu miliki. Ketersediaan pemrosesan bergantung pada akses sumber video yang sah.", color = Color(0xFF7188A4), fontSize = 10.sp, lineHeight = 15.sp)
            Text("KIKO CLIPPER AI • Versi 1.2", color = Color(0xFF60758F), fontSize = 10.sp, modifier = Modifier.align(Alignment.CenterHorizontally))
        }
    }
}

private fun isYouTubeUrl(raw: String): Boolean = try {
    val uri = java.net.URI(raw.trim())
    val host = (uri.host ?: "").lowercase().removePrefix("www.")
    (host == "youtube.com" || host.endsWith(".youtube.com") || host == "youtu.be") &&
        (uri.scheme == "https" || uri.scheme == "http") &&
        (host == "youtu.be" && uri.path.trim('/').isNotEmpty() || uri.path == "/watch" && !uri.rawQuery.isNullOrBlank() || uri.path.startsWith("/shorts/") || uri.path.startsWith("/embed/"))
} catch (_: Exception) { false }

private fun inspectYouTube(url: String, duration: Int, ratio: String, subtitle: Boolean): Pair<String, String> {
    if (BuildConfig.API_BASE_URL.contains("YOUR-SERVER-DOMAIN")) {
        return "" to "Tautan valid. Server AI belum dipasang. Atur API_BASE_URL setelah backend online."
    }
    return try {
        val payload = JSONObject().put("youtube_url", url).put("max_duration", duration).put("aspect_ratio", ratio).put("auto_subtitle", subtitle)
        val request = Request.Builder()
            .url(BuildConfig.API_BASE_URL.trimEnd('/') + "/api/youtube/inspect")
            .post(payload.toString().toRequestBody("application/json; charset=utf-8".toMediaType()))
            .build()
        val client = OkHttpClient.Builder().callTimeout(90, TimeUnit.SECONDS).build()
        client.newCall(request).execute().use { response ->
            val body = response.body?.string().orEmpty()
            val json = try { JSONObject(body) } catch (_: Exception) { JSONObject() }
            if (response.isSuccessful) {
                val title = json.optString("title", "Video YouTube")
                val message = json.optString("message", "Tautan berhasil diperiksa.")
                title to message
            } else "" to json.optString("detail", "Server merespons ${response.code}. Periksa konfigurasi backend.")
        }
    } catch (e: Exception) { "" to "Gagal memeriksa tautan: ${e.localizedMessage ?: "koneksi bermasalah"}" }
}
