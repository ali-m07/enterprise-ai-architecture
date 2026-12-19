# Enterprise AI Architecture
### A handbook assistant that knows when to ask for review

“Request access” could mean VPN access or production access. Picking the wrong procedure can send a user to the wrong approval queue. This Python reference service returns both candidates for review. Try adding “VPN” to see the decision change.

```mermaid
flowchart LR
 Q[Question] --> R[Rank handbook passages]
 R -->|Tie or weak evidence| H[Review required]
 R -->|Clear match| M{Model enabled?}
 M -->|No| E[Source excerpt]
 M -->|Yes| G[Ollama draft]
 G --> V{Quote in passage?}
 V -->|Yes| D[Draft with citation]
 V -->|No or error| H
```

## Run locally

Use Python 3.12 in a virtual environment.

```sh
python -m pip install -r requirements.txt
python -m unittest -v
python -m uvicorn app:app
```

Open [the interactive API](http://127.0.0.1:8000/docs) and try POST /ask with `{"question":"How do I request VPN access?"}`.

| Question | Default result | Why |
| --- | --- | --- |
| Request access | review | Two policies tie |
| Request VPN access | excerpt · IT-03 | VPN distinguishes the policy |
| Submit travel expense receipts | excerpt · FIN-01 | Finance policy matches |
| What is the salary? | review | No supporting document |

## Enable retrieval-augmented generation

Set `OLLAMA_MODEL` to an installed model name before starting the service. The default Ollama endpoint is `http://localhost:11434`. Override `OLLAMA_URL` only with a trusted endpoint. The question and winning passage are sent there. Model errors or a missing supporting quote return a review decision.

## Deploy to a local kind cluster

With a running default kind cluster and Docker:

```sh
docker build -t handbook:demo .
kind load docker-image handbook:demo
kubectl apply -f k8s.yaml
kubectl rollout status deployment/handbook
kubectl port-forward service/handbook 8000:80
```

Two stateless replicas serve the same four fictional policies. The manifest uses excerpt mode. To enable generation, configure both environment variables on the deployment with an Ollama address reachable from the pods.

## Design limits

- Retrieval counts distinct matching English terms. At least two terms and 60% coverage are required. These are demo thresholds. Evaluate them on labeled questions before changing the corpus.
- Quote matching verifies that text exists in the source. It cannot prove the answer follows from it. Generated answers remain drafts.
- Review is an API status. A caller must route it to a person. The service never grants access or creates tickets.
- Keep this unauthenticated demo private. For confidential documents, authenticate callers and filter documents by permission before ranking or sending any passage to a model.

[MIT license](LICENSE)
