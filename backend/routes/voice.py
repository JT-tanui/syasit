"""
Voice Routes Blueprint - Voice preview and TTS settings
"""
from flask import Blueprint, request, jsonify, send_file, Response
import io
import base64
import logging
from typing import Optional

logger = logging.getLogger(__name__)

voice_bp = Blueprint('voice', __name__, url_prefix='/api/voice')

# These will be set during blueprint registration
_tts_engine = None


def init_voice_routes(tts_engine):
    """Initialize voice routes with TTS engine dependency"""
    global _tts_engine
    _tts_engine = tts_engine


def get_profile_id() -> str:
    """Get profile ID from request headers"""
    return request.headers.get('X-Profile-ID', 'default')


@voice_bp.route('/preview', methods=['POST'])
def preview_voice():
    """
    Generate a voice preview saying "Hello there, I am [voice name]"
    
    Request body:
        voice_id: Voice ID to preview
        voice_name: Human-readable voice name (optional)
        provider: TTS provider (supertonic, elevenlabs, browser)
    
    Returns:
        Audio file (WAV) or base64-encoded audio
    """
    data = request.json or {}
    voice_id = data.get('voice_id', 'default')
    voice_name = data.get('voice_name', voice_id.replace('_', ' ').title())
    provider = data.get('provider', 'supertonic')
    return_base64 = data.get('base64', False)
    
    # Generate preview text
    preview_text = f"Hello there, I am {voice_name}. How can I assist you today?"
    
    try:
        if not _tts_engine:
            # Fallback: try to import and use Supertonic directly
            from backend.providers.tts.supertonic import SupertonicProvider
            tts = SupertonicProvider()
        else:
            tts = _tts_engine
        
        # Synthesize preview
        audio_data, sample_rate = tts.synthesize(
            text=preview_text,
            voice_id=voice_id,
            speed=1.0
        )
        
        # Convert to WAV
        import numpy as np
        wav_bytes = _numpy_to_wav(audio_data, sample_rate)
        
        if return_base64:
            audio_base64 = base64.b64encode(wav_bytes).decode('utf-8')
            return jsonify({
                'audio': audio_base64,
                'format': 'audio/wav',
                'voice_id': voice_id,
                'voice_name': voice_name,
            })
        else:
            return Response(
                wav_bytes,
                mimetype='audio/wav',
                headers={
                    'Content-Disposition': f'inline; filename="preview_{voice_id}.wav"'
                }
            )
            
    except Exception as e:
        logger.error(f"Voice preview failed: {e}")
        return jsonify({
            'error': str(e),
            'message': 'Voice preview generation failed'
        }), 500


@voice_bp.route('/voices', methods=['GET'])
def list_voices():
    """
    List available voices for the specified provider.
    
    Query params:
        provider: TTS provider (supertonic, elevenlabs, browser)
    """
    provider = request.args.get('provider', 'supertonic')
    
    try:
        if provider == 'supertonic':
            from backend.providers.tts.supertonic import SupertonicProvider
            tts = SupertonicProvider()
        elif provider == 'elevenlabs':
            from backend.providers.tts.elevenlabs import ElevenLabsProvider
            tts = ElevenLabsProvider()
        else:
            # Browser TTS - return browser defaults
            return jsonify({
                'voices': [
                    {'id': 'default', 'name': 'System Default'},
                    {'id': 'male', 'name': 'Male'},
                    {'id': 'female', 'name': 'Female'},
                ],
                'provider': 'browser'
            })
        
        voices = tts.get_available_voices()
        return jsonify({
            'voices': voices,
            'provider': provider
        })
        
    except Exception as e:
        logger.error(f"Failed to list voices: {e}")
        return jsonify({
            'error': str(e),
            'voices': []
        }), 500


@voice_bp.route('/synthesize', methods=['POST'])
def synthesize():
    """
    Synthesize text to speech.
    
    Request body:
        text: Text to synthesize
        voice_id: Voice to use
        provider: TTS provider
        speed: Speech rate (0.5-2.0)
    """
    data = request.json or {}
    text = data.get('text', '')
    voice_id = data.get('voice_id', 'default')
    provider = data.get('provider', 'supertonic')
    speed = float(data.get('speed', 1.0))
    return_base64 = data.get('base64', True)
    
    if not text:
        return jsonify({'error': 'No text provided'}), 400
    
    try:
        if provider == 'supertonic':
            from backend.providers.tts.supertonic import SupertonicProvider
            tts = SupertonicProvider()
        elif provider == 'elevenlabs':
            from backend.providers.tts.elevenlabs import ElevenLabsProvider
            tts = ElevenLabsProvider()
        else:
            return jsonify({'error': f'Unknown provider: {provider}'}), 400
        
        audio_data, sample_rate = tts.synthesize(
            text=text,
            voice_id=voice_id,
            speed=speed
        )
        
        wav_bytes = _numpy_to_wav(audio_data, sample_rate)
        
        if return_base64:
            audio_base64 = base64.b64encode(wav_bytes).decode('utf-8')
            return jsonify({
                'audio': audio_base64,
                'format': 'audio/wav',
            })
        else:
            return Response(wav_bytes, mimetype='audio/wav')
            
    except Exception as e:
        logger.error(f"Synthesis failed: {e}")
        return jsonify({'error': str(e)}), 500


def _numpy_to_wav(audio: 'np.ndarray', sample_rate: int) -> bytes:
    """Convert numpy audio array to WAV bytes"""
    import numpy as np
    import struct
    
    # Ensure audio is in correct format
    if audio.dtype != np.int16:
        # Normalize and convert to int16
        audio = np.clip(audio, -1.0, 1.0)
        audio = (audio * 32767).astype(np.int16)
    
    # Create WAV header
    num_samples = len(audio)
    num_channels = 1
    bits_per_sample = 16
    byte_rate = sample_rate * num_channels * bits_per_sample // 8
    block_align = num_channels * bits_per_sample // 8
    data_size = num_samples * block_align
    
    wav_buffer = io.BytesIO()
    
    # RIFF header
    wav_buffer.write(b'RIFF')
    wav_buffer.write(struct.pack('<I', 36 + data_size))
    wav_buffer.write(b'WAVE')
    
    # fmt chunk
    wav_buffer.write(b'fmt ')
    wav_buffer.write(struct.pack('<I', 16))  # chunk size
    wav_buffer.write(struct.pack('<H', 1))   # audio format (PCM)
    wav_buffer.write(struct.pack('<H', num_channels))
    wav_buffer.write(struct.pack('<I', sample_rate))
    wav_buffer.write(struct.pack('<I', byte_rate))
    wav_buffer.write(struct.pack('<H', block_align))
    wav_buffer.write(struct.pack('<H', bits_per_sample))
    
    # data chunk
    wav_buffer.write(b'data')
    wav_buffer.write(struct.pack('<I', data_size))
    wav_buffer.write(audio.tobytes())
    
    return wav_buffer.getvalue()
