package com.threesix.ghost

import kotlin.math.abs
import kotlin.math.atan2
import kotlin.math.hypot

data class PointMm(val x: Double, val y: Double)
data class Pose(val center: PointMm, val angle: Double) {
    fun distance(other: Pose) = hypot(center.x - other.center.x, center.y - other.center.y)
    fun turnTo(other: Pose): Double {
        val delta = (other.angle - angle) % 360.0
        return when {
            delta > 180 -> delta - 360
            delta < -180 -> delta + 360
            else -> delta
        }
    }

    companion object {
        fun fromCorners(corners: List<PointMm>): Pose {
            require(corners.size == 4)
            val center = PointMm(corners.sumOf { it.x } / 4, corners.sumOf { it.y } / 4)
            val dx = corners[1].x - corners[0].x
            val dy = corners[1].y - corners[0].y
            return Pose(center, (Math.toDegrees(atan2(dy, dx)) + 360) % 360)
        }
    }
}

object Kit {
    val ids = setOf(10, 11, 12)
    val anchors = listOf(PointMm(22.0,22.0), PointMm(275.0,22.0),
        PointMm(275.0,188.0), PointMm(22.0,188.0))
    fun name(id: Int) = when (id) { 10 -> "A"; 11 -> "B"; 12 -> "Deck"; else -> error("Unknown part") }
    fun valid(parts: Map<Int, Pose>): Boolean = parts.keys == ids && parts.values.all {
        it.center.x in 0.0..297.0 && it.center.y in 0.0..210.0 &&
            it.angle.isFinite() && it.angle >= 0 && it.angle < 360
    }
}

enum class Cue { MISSING, MOVE, TURN, HOLD, MATCH }
data class Verdict(val cue: Cue, val id: Int? = null, val degrees: Double = 0.0)

/** All times are monotonically increasing milliseconds. A lost frame cancels the check. */
class PlacementCheck(target: Map<Int, Pose>) {
    val expected = target.toMap()
    private val window = ArrayDeque<Pair<Long, Map<Int,Pose>>>()
    private var last = -1L
    init { require(Kit.valid(expected)) }

    fun reset() { window.clear(); last = -1 }

    fun observe(ms: Long, parts: Map<Int, Pose>?): Verdict {
        fun reject(v: Verdict): Verdict { window.clear(); return v }
        if (ms <= last) return reject(Verdict(Cue.MISSING))
        if (ms - last > 200) window.clear()
        last = ms
        if (parts == null || !Kit.valid(parts)) return reject(Verdict(Cue.MISSING))
        for (id in Kit.ids) {
            val ideal = expected.getValue(id)
            val current = parts.getValue(id)
            if (current.distance(ideal) > 8.0) return reject(Verdict(Cue.MOVE, id))
            val turn = current.turnTo(ideal)
            if (abs(turn) > 12.0) return reject(Verdict(Cue.TURN, id, turn))
        }
        // Keep the predecessor of the 500 ms cutoff so uneven sampling can still pass.
        while (window.size > 1 && window[1].first <= ms - 500) window.removeFirst()
        if (window.any { (_, old) -> Kit.ids.any { id ->
            val now = parts.getValue(id)
            val then = old.getValue(id)
            now.distance(then) > 3.0 || abs(now.turnTo(then)) > 5.0
        }}) window.clear()
        window.addLast(ms to parts.toMap())
        return Verdict(if (window.size >= 5 && ms - window.first().first >= 500) Cue.MATCH else Cue.HOLD)
    }
}
