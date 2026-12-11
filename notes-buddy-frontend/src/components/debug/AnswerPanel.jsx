import StageCard from "./StageCard";

function AnswerPanel({answerResult}) {
    if (!answerResult) {
        return null;
    }

    return (
        <StageCard title="Final Answer">
            <div className="whitespace-pre-wrap leading-relaxed">
                {answerResult.answer}
            </div>

            {answerResult.sources?.length > 0 && (
                <div className="mt-6">

                    <h3 className="font-medium mb-2">
                        Sources
                    </h3>
                    <ul className="space-y-2">
                        {answerResult.sources.map((source, index) => (
                            <li
                                key={index}
                                className="border rounded p-3"
                            >
                                <div className="font-medium">
                                    {source.document_name}
                                </div>

                                <div className="text-sm text-gray-500">
                                    Chunk {source.chunk_index}
                                </div>
                            </li>
                        ))}
                    </ul>
                </div>
            )}
        </StageCard>
    );
}

export default AnswerPanel;