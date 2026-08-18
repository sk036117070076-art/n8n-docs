/*
This script contains the functonality for the n8nFeedback.html partial
*/

// Send an event to Google Analytics, returning whether it was sent
function sendGtagEvent(eventName, eventParams) {{
    if (typeof gtag === 'undefined') {{
        console.warn('Google Analytics (gtag) not found. Event not sent.');
        return false;
    }}

    try {{
        gtag('event', eventName, eventParams);
        return true;
    }} catch (error) {{
        console.error('Error sending GA event:', error);
        return false;
    }}
}}

function currentPageParams() {{
    return {
        'page_location': window.location.href,
        'page_title': document.title
    };
}}

function showElement(id) {{
    document.getElementById('n8n-ratings-feedback').style.display = 'none';
    document.getElementById('n8n-feedback-thank-you-message').style.display = 'none';
    document.getElementById('n8n-feedback-comment').style.display = 'none';
    document.getElementById(id).style.display = 'flex';

    // Focus the input if showing the feedback form
    if (id === 'n8n-feedback-comment') {{
        setTimeout(() => {{
            const input = document.getElementById('n8n-feedback-input');
            input.focus();
            input.onkeydown = function(e) {
                if (e.key === 'Enter') {{
                    submitFeedback();
                }}
            };
        }}, 0);
    }}
}}

function handleRating(rating) {{
    sendGtagEvent('feedback', Object.assign({ 'feedback_rating': rating }, currentPageParams()));

    if (rating === 'positive') {{
        showElement('n8n-feedback-thank-you-message');
    }} else {{
        showElement('n8n-feedback-comment');
    }}
}}

function submitFeedback() {{
    const feedbackText = document.getElementById('n8n-feedback-input').value;
    const eventParams = Object.assign({
        'feedback_text': feedbackText,
        'feedback_length': feedbackText.length
    }, currentPageParams());

    if (sendGtagEvent('feedback_submitted', eventParams)) {{
        plausible("Feedback Comment", { props: { page: eventParams.page_location, feedback_text: eventParams.feedback_text, feedback_length: eventParams.feedback_length } });
    }}
    showElement('n8n-feedback-thank-you-message');
}}