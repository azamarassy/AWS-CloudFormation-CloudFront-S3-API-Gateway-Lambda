import json

def lambda_handler(event, context):
    """
    This is a placeholder Lambda function.
    Please replace this with your actual backend logic.
    """
    print(f"Received event: {json.dumps(event)}")
    
    return {
        'statusCode': 200,
        'headers': {
            'Content-Type': 'application/json'
        },
        'body': json.dumps({
            'message': 'Hello from Lambda!',
            'data': 'This is some sample data.'
        })
    }
