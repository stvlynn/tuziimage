# Tuzi Image Generation Plugin

**Author:** 兔子CC (tuzicc)  
**Version:** 0.0.1  
**Type:** Dify Plugin Tool

## Description

Tuzi Image Generation Plugin is a powerful AI image generation tool that integrates with Tuzi's Gemini API. It supports both text-to-image and image-to-image generation with multi-image input capabilities, intelligent retry mechanisms, and comprehensive error handling.

## Features

- **Multi-Image Input**: Support for multiple input images as reference or for image-to-image generation
- **Text-to-Image Generation**: Generate images from detailed text prompts
- **Image-to-Image Generation**: Transform existing images based on text descriptions
- **Streaming Response**: Real-time processing with streaming API responses
- **Intelligent Retry**: Automatic retry mechanism for quota limits and timeouts
- **Mixed Content Processing**: Handles both base64 encoded images and URL images
- **Comprehensive Error Handling**: Robust error handling with detailed feedback
- **Progress Tracking**: Real-time progress updates during generation process

## Installation

1. Copy the plugin directory to your Dify plugins folder
2. Install the required dependencies:
   ```bash
   cd tuziimage
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

## Configuration

### Required Credentials

1. **API Key** (Required)
   - Your Tuzi API key for authentication
   - Get your API key from [Tuzi Platform](https://api.tu-zi.com)

2. **Base URL** (Optional)
   - Default: `https://api.tu-zi.com/v1`
   - Custom endpoint URL if using a different server

3. **Model Name** (Optional)
   - Default: `gemini-2.5-flash-image`
   - Specify the model to use for image generation

## Usage Examples

### Basic Text-to-Image Generation
```
Generate a beautiful landscape with mountains and a lake at sunset
```

### Image-to-Image Generation with Input Files
1. Upload reference images through the input images parameter
2. Provide a text prompt describing the desired transformation
3. The system will process both the images and prompt together

### Advanced Configuration
- **Max Retries**: Set between 1-10 (default: 3)
- **Timeout**: Set between 30-300 seconds (default: 120)

## Troubleshooting

### Common Issues

1. **Invalid API Key**
   - Verify your API key is correct
   - Check if the key has proper permissions

2. **Timeout Errors**
   - Increase the timeout parameter (default: 120s)
   - Check your network connection

3. **Quota Exceeded**
   - Check your API usage limits
   - Wait for quota reset or upgrade your plan

## Support

For support and questions:
- Check the troubleshooting section above
- Review the error messages for specific guidance
- Contact the author through the Tuzi platform

