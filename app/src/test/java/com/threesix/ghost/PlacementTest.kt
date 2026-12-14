package com.threesix.ghost

import org.junit.Assert.*
import org.junit.Test

class PlacementTest {
    private fun layout(dx: Double = 0.0, angle: Double = 0.0) = mapOf(
        10 to Pose(PointMm(188.5,94.0),0.0),
        11 to Pose(PointMm(108.5 + dx,94.0),angle),
        12 to Pose(PointMm(148.5,48.0),0.0)
    )
    private val check = PlacementCheck(layout())
    private fun feed(vararg ts: Long) = ts.map { check.observe(it,layout()).cue }.last()

    @Test fun angleWrap() {
        val p = layout(angle=359.0).getValue(11)
        val q = layout(angle=1.0).getValue(11)
        assertEquals(2.0,p.turnTo(q),0.001)
        assertEquals(-2.0,q.turnTo(p),0.001)
    }
    @Test fun thresholds() {
        assertEquals(Cue.HOLD,check.observe(0,layout(8.0,12.0)).cue)
        assertEquals(Cue.MOVE,check.observe(50,layout(8.1)).cue)
        assertEquals(Cue.TURN,check.observe(100,layout(angle=12.1)).cue)
        assertEquals(Cue.TURN,check.observe(150,layout(angle=180.0)).cue)
    }
    @Test fun dwellAndContinuousRecheck() {
        assertEquals(Cue.HOLD,feed(0,100,200,300,400,499))
        assertEquals(Cue.MATCH,feed(500))
        assertEquals(Cue.MATCH,feed(573,680))
        assertEquals(Cue.MISSING,check.observe(700,layout()-11).cue)
        assertEquals(Cue.HOLD,feed(750))
    }
    @Test fun staleAndLost() {
        assertEquals(Cue.HOLD,feed(0,125,250,375,576))
        assertEquals(Cue.MISSING,feed(576))
        assertEquals(Cue.MISSING,check.observe(620,null).cue)
        assertEquals(Cue.HOLD,feed(680,820,980,1150))
    }
    @Test fun stability() {
        feed(0,120,250,375)
        assertEquals(Cue.HOLD,check.observe(500,layout(3.5)).cue)
        assertEquals(Cue.HOLD,check.observe(550,layout(3.5,6.0)).cue)
    }
    @Test fun wrongIdentity() {
        val m=layout()
        assertEquals(Cue.MOVE,check.observe(0,m+mapOf(10 to m.getValue(11),11 to m.getValue(10))).cue)
    }
    @Test fun insufficientFrames() { assertEquals(Cue.HOLD,feed(0,165,330,500)) }
    @Test fun invalidInputs() {
        assertEquals(Cue.MISSING,check.observe(0,layout(Double.NaN)).cue)
        assertThrows(IllegalArgumentException::class.java) { PlacementCheck(layout()-12) }
    }
    @Test fun poseFromDecodedCorners() {
        val p = Pose.fromCorners(listOf(PointMm(12.0,12.0),PointMm(12.0,36.0),PointMm(-12.0,36.0),PointMm(-12.0,12.0)))
        assertEquals(90.0,p.angle,0.001)
        assertEquals(PointMm(0.0,24.0),p.center)
    }
}
