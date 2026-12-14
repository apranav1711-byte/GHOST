package com.threesix.ghost

import androidx.test.platform.app.InstrumentationRegistry
import org.junit.Assert.*
import org.junit.Test
import org.opencv.android.OpenCVLoader
import org.opencv.core.*
import org.opencv.imgcodecs.Imgcodecs
import org.opencv.imgproc.Imgproc

class BenchTest {
    @Test fun realDetectorHandlesAllRotationsAndMissingCorner() {
        assertTrue(OpenCVLoader.initLocal())
        val app = InstrumentationRegistry.getInstrumentation().context
        val bytes = app.assets.open("bench.png").use { it.readBytes() }
        val source = MatOfByte(*bytes)
        val image = Imgcodecs.imdecode(source, Imgcodecs.IMREAD_GRAYSCALE)
        val reader = BoardReader()
        try {
            repeat(4) {
                val board = requireNotNull(reader.read(image))
                assertEquals(Kit.ids,board.parts.keys)
                assertEquals(55.0,board.parts.getValue(10).center.x,0.8)
                assertEquals(242.0,board.parts.getValue(11).center.x,0.8)
                assertEquals(151.0,board.parts.getValue(12).center.y,0.8)
                assertTrue(board.parts.values.all { it.angle < 2 || it.angle > 358 })
                Core.rotate(image,image,Core.ROTATE_90_CLOCKWISE)
            }
            Imgproc.rectangle(image,Point(0.0,0.0),Point(130.0,130.0),Scalar(255.0),-1)
            assertNull(reader.read(image))
        } finally {
            source.release()
            image.release()
        }
    }
}
