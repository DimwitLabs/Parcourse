from pydantic import BaseModel, Field

# A twelve-hour video has under thirty thousand caption lines, and none is a paragraph.
MOST_SEGMENTS = 50_000
LONGEST_SEGMENT = 5_000


class TranscriptRequest(BaseModel):
    url: str = Field(max_length=2_000)


class TranscriptSegment(BaseModel):
    text: str = Field(max_length=LONGEST_SEGMENT)
    start: float
    duration: float


class Chapter(BaseModel):
    title: str
    start_seconds: float
    end_seconds: float


class TranscriptResponse(BaseModel):
    video_id: str
    video_title: str = ""
    channel: str = ""
    channel_url: str = ""
    segments: list[TranscriptSegment]
    chapters: list[Chapter] = []
