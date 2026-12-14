package com.threesix.ghost

import org.opencv.calib3d.Calib3d
import org.opencv.core.CvType
import org.opencv.core.Mat
import org.opencv.core.MatOfPoint2f
import org.opencv.core.Point
import org.opencv.objdetect.ArucoDetector
import org.opencv.objdetect.Objdetect
import kotlin.math.*

data class Pixel(val x: Double, val y: Double) {
    fun distance(b: Pixel) = hypot(x-b.x, y-b.y)
}

class Projection(private val h: DoubleArray) {
    fun at(x: Double, y: Double): Pixel? {
        val w = x*h[6]+y*h[7]+h[8]
        if (abs(w) < 1e-8) return null
        val u = (x*h[0]+y*h[1]+h[2])/w
        val v = (x*h[3]+y*h[4]+h[5])/w
        return if (u.isFinite() && v.isFinite()) Pixel(u,v) else null
    }
}

data class Board(val screen: Projection, val parts: Map<Int,Pose>, val rms: Double)

/** Single analysis thread. Raw buffer pixels throughout. Rotation belongs to the view. */
class BoardReader {
    private val detector = ArucoDetector(Objdetect.getPredefinedDictionary(Objdetect.DICT_4X4_50))
    private val reference = Kit.anchors.flatMap { (x,y) ->
        listOf(Point(x-13,y-13),Point(x+13,y-13),Point(x+13,y+13),Point(x-13,y+13))
    }

    fun read(gray: Mat): Board? {
        require(gray.type() == CvType.CV_8UC1)
        val boxes = ArrayList<Mat>()
        val ids = Mat()
        try {
            detector.detectMarkers(gray, boxes, ids)
            val marks = mutableMapOf<Int,List<Pixel>>()
            for ((i, box) in boxes.withIndex()) {
                val id = ids.get(i,0)[0].toInt()
                if (id !in 0..3 && id !in Kit.ids) continue
                if (id in marks) return null
                val corners = (0..3).map { k -> box.get(0,k).let { Pixel(it[0],it[1]) } }
                marks[id] = corners
            }
            val width = max(gray.cols(),gray.rows())
            val board = (0..3).flatMap { marks[it] ?: return null }
            val centers = board.chunked(4).map { group ->
                Pixel(group.sumOf { it.x }/4,group.sumOf { it.y }/4)
            }
            val area = centers.indices.sumOf { i ->
                val a=centers[i]; val b=centers[(i+1)%4]; val c=centers[(i+2)%4]
                if ((b.x-a.x)*(c.y-b.y) <= (b.y-a.y)*(c.x-b.x)) return null
                a.x*b.y-a.y*b.x
            } / 2
            if (area < gray.cols()*gray.rows()*0.20) return null
            val scale = width/1280.0
            for (id in 0..3) {
                val p = marks.getValue(id)
                if (p.indices.any { p[it].distance(p[(it+1)%4]) < 24*scale }) return null
            }
            return fit(board,marks,scale)
        } finally {
            boxes.forEach { it.release() }
            ids.release()
        }
    }

    private fun fit(board: List<Pixel>, marks: Map<Int,List<Pixel>>, scale: Double): Board? {
        val src = MatOfPoint2f(*reference.toTypedArray())
        val dst = MatOfPoint2f(*board.map { Point(it.x,it.y) }.toTypedArray())
        val mask = Mat()
        var h: Mat? = null
        var inverse: Mat? = null
        try {
            h = Calib3d.findHomography(src,dst,Calib3d.RANSAC,3.0*scale,mask)
            if (h.empty()) return null
            val inliers = board.indices.filter { mask.get(it,0)[0] > 0 }
            if (inliers.size < 12 || (0..3).any { id -> inliers.count { it/4 == id } < 2 }) return null
            val screen = Projection(DoubleArray(9).also { h.get(0,0,it) })
            val rms = sqrt(inliers.sumOf { i ->
                val p = reference[i]
                val predicted = screen.at(p.x,p.y) ?: return null
                predicted.distance(board[i]).pow(2)
            } / inliers.size)
            if (rms > 2.5*scale) return null
            inverse = h.inv()
            val toMat = Projection(DoubleArray(9).also { inverse.get(0,0,it) })
            val parts = mutableMapOf<Int, Pose>()
            for (id in Kit.ids) {
                val raw = marks[id] ?: continue
                val pts = raw.map { p -> toMat.at(p.x,p.y)?.let { PointMm(it.x,it.y) } ?: return null }
                if (pts.indices.any { k ->
                    val a=pts[k]; val b=pts[(k+1)%4]
                    hypot(a.x-b.x,a.y-b.y) !in 20.0..28.0
                }) continue
                parts[id] = Pose.fromCorners(pts)
            }
            return Board(screen,parts,rms)
        } finally {
            src.release(); dst.release(); mask.release(); h?.release(); inverse?.release()
        }
    }
}
