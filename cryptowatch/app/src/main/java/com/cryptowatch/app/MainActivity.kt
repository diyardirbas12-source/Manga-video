package com.cryptowatch.app

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

private val Navy = Color(0xFF101827)
private val Panel = Color(0xFF1B2738)
private val Mint = Color(0xFF55D6A5)

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent {
            MaterialTheme(colorScheme = darkColorScheme(
                background = Navy,
                surface = Panel,
                primary = Mint,
                onPrimary = Navy,
                onBackground = Color.White,
                onSurface = Color.White
            )) {
                Surface(modifier = Modifier.fillMaxSize(), color = Navy) {
                    CryptoWatchHome()
                }
            }
        }
    }
}

@Composable
private fun CryptoWatchHome() {
    LazyColumn(
        modifier = Modifier.fillMaxSize().padding(20.dp),
        verticalArrangement = Arrangement.spacedBy(16.dp)
    ) {
        item {
            Text("CryptoWatch", fontSize = 28.sp, fontWeight = FontWeight.Bold)
            Text("شاهد المحتوى واجمع المكافآت المؤهلة", color = Color.LightGray)
        }
        item {
            Card(
                shape = RoundedCornerShape(20.dp),
                colors = CardDefaults.cardColors(containerColor = Panel),
                modifier = Modifier.fillMaxWidth()
            ) {
                Column(Modifier.padding(20.dp)) {
                    Text("الرصيد المتاح", color = Color.LightGray)
                    Spacer(Modifier.height(8.dp))
                    Text("0.00 USDT", fontSize = 32.sp, fontWeight = FontWeight.Bold)
                    Text("شبكة السحب المخططة: BNB Smart Chain (BEP-20)", fontSize = 12.sp, color = Color.LightGray)
                    Spacer(Modifier.height(16.dp))
                    OutlinedButton(onClick = { /* WalletConnect integration is not wired yet. */ }) {
                        Text("ربط محفظة خارجية — قريباً")
                    }
                }
            }
        }
        item {
            Text("المهام المتاحة", fontSize = 20.sp, fontWeight = FontWeight.SemiBold)
            TaskCard("عروض BitLabs", "استبيانات وألعاب وعروض؛ تتطلب إعداد حساب الناشر وتسجيل الدخول", "بانتظار الإعداد")
            TaskCard("مكافآت يومية", "ستُفعّل بعد ربط نظام المكافآت والتحقق", "قريباً")
        }
        item {
            Text("السحوبات", fontSize = 20.sp, fontWeight = FontWeight.SemiBold)
            Card(colors = CardDefaults.cardColors(containerColor = Panel)) {
                Text(
                    "لا توجد معاملات. لن يظهر أي مبلغ على أنه قابل للسحب قبل تأكيده من الخادم وتمويل رصيد المكافآت.",
                    modifier = Modifier.padding(16.dp),
                    color = Color.LightGray
                )
            }
        }
        item {
            Text(
                "نسخة تطوير أولية — لا توجد حالياً مدفوعات أو مشاهدة إعلانية مدفوعة مفعّلة.",
                color = Color(0xFFFFC56B),
                fontSize = 12.sp
            )
        }
    }
}

@Composable
private fun TaskCard(title: String, description: String, status: String) {
    Card(
        modifier = Modifier.fillMaxWidth().padding(top = 8.dp),
        colors = CardDefaults.cardColors(containerColor = Panel)
    ) {
        Row(
            modifier = Modifier.fillMaxWidth().padding(16.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.SpaceBetween
        ) {
            Column(Modifier.weight(1f)) {
                Text(title, fontWeight = FontWeight.SemiBold)
                Text(description, color = Color.LightGray, fontSize = 12.sp)
            }
            Text(status, color = Mint, fontSize = 12.sp)
        }
    }
}
