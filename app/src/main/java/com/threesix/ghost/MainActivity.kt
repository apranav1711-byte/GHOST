package com.threesix.ghost

import android.Manifest
import android.content.pm.PackageManager
import android.graphics.*
import android.os.Bundle
import android.os.SystemClock
import android.view.*
import android.widget.*
import androidx.activity.ComponentActivity
import androidx.activity.result.contract.ActivityResultContracts
import androidx.camera.core.*
import androidx.camera.lifecycle.ProcessCameraProvider
import androidx.camera.view.PreviewView
import androidx.camera.view.transform.CoordinateTransform
import androidx.camera.view.transform.ImageProxyTransformFactory
import androidx.camera.view.transform.OutputTransform
import org.opencv.android.OpenCVLoader
import org.opencv.core.CvType
import org.opencv.core.Mat
import java.util.concurrent.Executors
import kotlin.math.*

/** Bench diagnostic. The reference is measured, held in RAM and never shared. */
@androidx.camera.view.TransformExperimental
class MainActivity : ComponentActivity() {
    private val executor = Executors.newSingleThreadExecutor()
    private val reader by lazy { BoardReader() }
    private lateinit var preview: PreviewView
    private lateinit var panel: TextView
    private lateinit var action: Button
    private lateinit var ink: BenchOverlay
    private var generation = 0
    private var locked = 0
    private var lastFrame = -1L
    private var check: PlacementCheck? = null
    private var steady: PlacementCheck? = null
    private var ready: Map<Int,Pose>? = null
    private val expire = Runnable { lose("Show all four corners") }
    private val permission = registerForActivityResult(ActivityResultContracts.RequestPermission()) { granted ->
        if (granted) preview.post { start() } else requestView()
    }
    private fun dp(n: Int) = (n*resources.displayMetrics.density).roundToInt()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setBackgroundColor(Color.rgb(11,21,38))
            setOnApplyWindowInsetsListener { v, ins ->
                @Suppress("DEPRECATION")
                v.setPadding(ins.systemWindowInsetLeft,ins.systemWindowInsetTop,ins.systemWindowInsetRight,ins.systemWindowInsetBottom)
                ins
            }
        }
        root.addView(TextView(this).apply {
            text = getString(R.string.title_lab)
            setTextColor(ACCENT); textSize = 17f; typeface = Typeface.DEFAULT_BOLD
            setPadding(dp(20),dp(14),dp(20),dp(12))
        })
        preview = PreviewView(this).apply {
            implementationMode = PreviewView.ImplementationMode.COMPATIBLE
            scaleType = PreviewView.ScaleType.FIT_CENTER
        }
        ink = BenchOverlay()
        val stage = FrameLayout(this).apply { addView(preview); addView(ink) }
        root.addView(stage,LinearLayout.LayoutParams(-1,0,1f))
        panel = TextView(this).apply {
            textSize = 17f; setTextColor(Color.WHITE)
            setPadding(dp(16),dp(8),dp(16),dp(8)); gravity = Gravity.CENTER
            minLines = 2
        }
        root.addView(panel)
        action = Button(this).apply { setBackgroundColor(ACCENT); setTextColor(Color.BLACK) }
        root.addView(action,LinearLayout.LayoutParams(-1,dp(52)).apply {
            setMargins(dp(16),0,dp(16),dp(14))
        })
        setContentView(root)
        if (!OpenCVLoader.initLocal()) {
            panel.setText(R.string.native_error);action.visibility=View.GONE
        } else if (checkSelfPermission(Manifest.permission.CAMERA)==PackageManager.PERMISSION_GRANTED) {
            preview.post { start() }
        } else requestView()
    }

    private fun requestView() {
        panel.setText(R.string.camera_prompt)
        action.isEnabled = true
        action.setText(R.string.camera)
        action.setOnClickListener { permission.launch(Manifest.permission.CAMERA) }
    }

    private fun start() {
        val token = ++generation
        action.setOnClickListener {
            if (check != null) {
                check = null
                lose("Set up a new reference")
            } else {
                val target = ready ?: return@setOnClickListener
                if (SystemClock.elapsedRealtime()-lastFrame >= 250) return@setOnClickListener
                check = PlacementCheck(target)
                ready = null
                action.setText(R.string.reset)
                panel.setText(R.string.saved)
            }
        }
        lose("Starting the rear camera")
        val provider = ProcessCameraProvider.getInstance(this)
        provider.addListener({
            if (token!=generation || isDestroyed) return@addListener
            try {
                val camera = provider.get()
                val live = Preview.Builder().build().also { it.surfaceProvider = preview.surfaceProvider }
                val frames = ImageAnalysis.Builder()
                    .setBackpressureStrategy(ImageAnalysis.STRATEGY_KEEP_ONLY_LATEST).build()
                val transform = ImageProxyTransformFactory()
                frames.setAnalyzer(executor) { image ->
                    val now = SystemClock.elapsedRealtime()
                    try {
                        val source = transform.getOutputTransform(image)
                        val board = detect(image)
                        runOnUiThread {
                            if (token==generation && lifecycle.currentState.isAtLeast(androidx.lifecycle.Lifecycle.State.RESUMED))
                                present(board,source,now)
                        }
                    } catch (e: Exception) {
                        runOnUiThread { if (token==generation) lose("Camera analysis interrupted") }
                    } finally { image.close() }
                }
                val group = UseCaseGroup.Builder().addUseCase(live).addUseCase(frames)
                    .setViewPort(requireNotNull(preview.viewPort)).build()
                camera.bindToLifecycle(this,CameraSelector.DEFAULT_BACK_CAMERA,group)
            } catch (e: Exception) {
                lose("Rear camera unavailable. Reopen to retry.")
            }
        },mainExecutorCompat())
    }

    private fun mainExecutorCompat() = androidx.core.content.ContextCompat.getMainExecutor(this)

    // ImageAnalysis defaults to YUV_420_888. Use the full Y plane with its actual row stride.
    private fun detect(frame: ImageProxy): Board? {
        val y = frame.planes.first()
        require(y.pixelStride == 1)
        val gray = Mat(frame.height,frame.width,CvType.CV_8UC1,y.buffer.slice(),y.rowStride.toLong())
        return try { reader.read(gray) } finally { gray.release() }
    }

    private fun lose(reason: String) {
        ink.update(null,null,null,null)
        lastFrame = -1
        locked=0; ready=null; steady=null; check?.reset()
        panel.text=reason
        action.setText(if (check==null) R.string.save else R.string.reset)
        action.isEnabled=check!=null
        action.alpha=if(action.isEnabled) 1f else .45f
    }

    private fun present(board: Board?, source: OutputTransform, ms: Long) {
        val output = preview.outputTransform
        val age = SystemClock.elapsedRealtime()-ms
        if (board==null || output==null || age >= 250) return lose("Show all four corners of the GHOST mat")
        if (lastFrame>=0 && (ms<=lastFrame || ms-lastFrame>200)) lose("Hold steady")
        lastFrame = ms
        panel.removeCallbacks(expire)
        panel.postDelayed(expire,250-age)
        if (++locked < 5) { panel.text=getString(R.string.locking); return }
        val parts = board.parts
        val valid = Kit.valid(parts)
        val judge = check
        val result = judge?.observe(ms,parts)
        if (!valid) steady = null
        if (judge==null && valid) {
            val probe = steady ?: PlacementCheck(parts).also { steady=it }
            val v = probe.observe(ms,parts)
            if (v.cue==Cue.MOVE || v.cue==Cue.TURN) steady=null
            ready = if(v.cue==Cue.MATCH) parts else null
        } else ready=null
        val message = when {
            !valid -> "Uncover all three part markers"
            judge==null -> if (ready!=null) "Layout stable. Save it, then move a part." else "Hold all three pieces still"
            result?.cue==Cue.MOVE -> "Move "+Kit.name(requireNotNull(result.id))+" to its outline"
            result?.cue==Cue.TURN -> "Turn "+Kit.name(requireNotNull(result.id))+" "+abs(result.degrees).roundToInt()+"° "+if(result.degrees>0)"clockwise" else "counterclockwise"
            result?.cue==Cue.MATCH -> "All three parts match"
            else -> "Checking placement…"
        }
        panel.text = message
        action.isEnabled = judge!=null || ready!=null
        action.alpha=if (action.isEnabled) 1f else .45f
        val transform = CoordinateTransform(source,output)
        ink.update(board,transform,judge?.expected,result)
    }

    override fun onPause() {
        panel.removeCallbacks(expire)
        if(lastFrame>=0) lose("Camera paused")
        super.onPause()
    }
    override fun onDestroy() {
        generation++
        panel.removeCallbacks(expire)
        executor.shutdown()
        super.onDestroy()
    }

    private inner class BenchOverlay : View(this@MainActivity) {
        private val pen = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            style = Paint.Style.STROKE
            strokeWidth = dp(2).toFloat()
        }
        private val strokes = mutableListOf<Pair<FloatArray,Int>>()

        override fun onDraw(canvas: Canvas) {
            super.onDraw(canvas)
            for ((data, color) in strokes) {
                pen.color = color
                for (i in 2 until data.size step 2)
                    canvas.drawLine(data[i-2],data[i-1],data[i],data[i+1],pen)
            }
        }

        fun update(b: Board?, tr: CoordinateTransform?, expected: Map<Int,Pose>?, verdict: Verdict?) {
            strokes.clear()
            invalidate()
            if (b == null || tr == null) return
            fun stroke(points: List<PointMm>, color: Int) {
                val data=FloatArray(points.size*2)
                points.forEachIndexed { i,p ->
                    val q=b.screen.at(p.x,p.y) ?: return
                    data[i*2]=q.x.toFloat();data[i*2+1]=q.y.toFloat()
                }
                tr.mapPoints(data)
                strokes.add(data to color)
            }
            stroke(Kit.anchors+Kit.anchors.first(),ACCENT)
            if (b.parts.isEmpty()) {
                for(x in listOf(65.0,148.5,232.0)) for(y in listOf(53.0,105.0,157.0)) {
                    stroke(listOf(PointMm(x-4,y),PointMm(x+4,y)),ACCENT)
                    stroke(listOf(PointMm(x,y-4),PointMm(x,y+4)),ACCENT)
                }
            }
            val targets=expected ?: return
            for ((id,p) in targets) {
                val a=Math.toRadians(p.angle)
                val x=if (id==12) 58.0 else 18.0
                fun local(u: Double,v: Double) = PointMm(p.center.x+u*cos(a)-v*sin(a),p.center.y+u*sin(a)+v*cos(a))
                val color = if (id==verdict?.id) Color.rgb(255,127,88) else Color.CYAN
                stroke(listOf(local(-x,-18.0),local(x,-18.0),local(x,18.0),local(-x,18.0),local(-x,-18.0)),color)
                stroke(listOf(local(-4.0,-19.0),local(0.0,-24.0),local(4.0,-19.0)),color)
            }
        }
    }

    companion object { private val ACCENT=Color.rgb(198,252,114) }
}
