import { NextRequest, NextResponse } from 'next/server';

// Backend URL - default to port 7860 (actual running port)
const BACKEND_URL = process.env.BACKEND_URL || 'http://localhost:7860';
const TENANT_ID = process.env.TENANT_ID || 'default';

export async function POST(request: NextRequest) {
  try {
    const body = await request.json();
    
    // Ensure proper request format
    const requestPayload = {
      question: body.question || body.query || '',
      user_id: body.user_id || body.userId || 'anonymous',
      employee_type: body.employee_type || 'generic',
      context: body.context || {}
    };

    console.log('[AI Proxy] Forwarding request to:', `${BACKEND_URL}/ask`);
    console.log('[AI Proxy] Payload:', JSON.stringify(requestPayload).substring(0, 100));
    
    const response = await fetch(`${BACKEND_URL}/ask`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-Tenant-ID': TENANT_ID,
        'X-User-ID': requestPayload.user_id,
      },
      body: JSON.stringify(requestPayload),
    });

    console.log('[AI Proxy] Backend response status:', response.status);

    if (!response.ok) {
      const error = await response.json().catch(() => ({ 
        detail: 'Unknown error',
        message: `Backend returned ${response.status}` 
      }));
      
      console.error('[AI Proxy] Backend error:', error);
      
      return NextResponse.json(
        { 
          error: error.detail || error.message || 'Backend error',
          status: response.status,
          backend_url: BACKEND_URL
        },
        { status: response.status }
      );
    }

    const data = await response.json();
    console.log('[AI Proxy] Success! Response keys:', Object.keys(data));
    
    return NextResponse.json(data);

  } catch (error) {
    console.error('[AI Proxy] Connection error:', error);
    return NextResponse.json(
      { 
        error: 'Failed to connect to backend',
        details: error instanceof Error ? error.message : 'Unknown error',
        backend_url: BACKEND_URL
      },
      { status: 503 }
    );
  }
}
