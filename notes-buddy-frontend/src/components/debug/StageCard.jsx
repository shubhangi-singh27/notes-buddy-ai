import {useState} from "react";
function StageCard({
    title,
    children,
    defaultExpanded = true,
}) {
    const [isExpanded, setIsExpanded] = useState(defaultExpanded);

    return (
        <div className="border rounded-lg mt-6">
            {/*Stage header*/}
            <button
                type="button"
                onClick={() => setIsExpanded(prev => !prev)}
                className="w-full flex items-center justify-between p-4 text-left"
            >
                <h2 className="text-xl font-semibold">
                    {title}
                </h2>
                <span className="text-lg">
                    {isExpanded ? "-" : "+"}
                </span>
            </button>

            {/* Stage Content */}
            {isExpanded && (
                <div className="border-t p-5">
                    {children}
                </div>
            )}
        </div>
    );
}

export default StageCard;