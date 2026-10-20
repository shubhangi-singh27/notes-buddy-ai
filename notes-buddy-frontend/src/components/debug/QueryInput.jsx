function QueryInput({
    question,
    onQuestionChange,
    loading,
    onSubmit
}) {
    return (
        <form onSubmit={onSubmit}>
            <textarea
                value={question}
                onChange={(e) => onQuestionChange(e.target.value)}
                onKeyDown={(e) => {
                    if (e.key === 'Enter' && !e.shiftKey) {
                        e.preventDefault();

                        if (question.trim() && !loading) {
                            onSubmit();
                        }
                    }
                }}
                placeholder="Ask a question..."
                className="w-full border rounded p-3 min-h-32"
            />

            <button
                type="submit"
                disabled={loading}
                className="mt-4 px-4 py-2 border rounded"
                >
                    {loading ? "Thinking..." : "Submit"}
            </button>
        </form>
    );
}

export default QueryInput;