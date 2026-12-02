# Retrieval-augmented generation and copyright

Retrieval-augmented generation (RAG) is a way of building AI assistants that answer questions from a document collection. The system splits each document into passages, stores them in an index, retrieves the passages most relevant to a question, and passes them to a language model that writes the answer.

Each step involves copying. Ingestion makes a copy of every document. The index keeps the passage text, because retrieval has to return the words themselves, not only numeric embeddings or keyword statistics. At answer time the retrieved passages are copied again into the model's prompt, and parts of them may be reproduced in the answer.

This makes retrieval different from model training. A trained model stores learned parameters, and developers argue that no work is kept in recognisable form. A retrieval index keeps the actual text and can reproduce it on demand, so the stored passages are much more clearly copies.

Courts have treated indexing kindly when the output does not replace the original. In Authors Guild v. Google (2015), scanning millions of books to build a search index that showed only short snippets was held to be fair use. The risk is greater when an assistant returns substantial verbatim text that substitutes for reading the source. The New York Times lawsuit against OpenAI and Microsoft alleges that chatbots reproduced and summarised its articles closely enough to compete with the newspaper itself.

Design measures can reduce this risk: limiting verbatim quotation, citing every source so readers can find the original, filtering out sources whose licences do not allow reuse, honouring takedown requests, and keeping an audit log of what was retrieved and cited.
