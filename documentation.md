# Bookstore: Deployment on Azure Cosmos DB and Azure Kubernetes Service

## 1. Project Overview
This project implements a RESTful bookstore API using Flask and PyMongo, and deploys it on Microsoft Azure. The application can perform CRUD (Create, Read, Update, Delete) operations on the `bookstore` database. This application is containerized using Docker and is stored in an Azure Container Registry (ACR) instance. 

The system is built on two services:

1. **Azure Cosmos DB (MongoDB API):** The application is first connected to a Cosmos DB instance that CRUD operations can be applied.
2. **Azure Kubernetes Service (AKS):** The same image is then applied to an AKS cluster and is configured using various `.yaml` files.

## 2. Prerequisites
The requirements are listed below:
- An active Azure subscription.
- [Azure CLI](https://learn.microsoft.com/cli/azure/install-azure-cli), logged in with `az login`
- `kubectl`, can be installed with `az aks install-cli`
- [Docker Desktop](https://www.docker.com/products/docker-desktop/), must be running.
- Python 3.12 and `pip`

To verify the tools in terminal:
```powershell
az --version
kubectl version --client
docker --version
python --version
```

## 3. Azure Cosmos DB (MongoDB API)
### 3.1 Setup
1. In the Azure Portal, search for **Azure Cosmos DB** and click **Create**.
2. In the **Other APIs** section choose **Azure Cosmos DB for MongoDB RU**.
3. Fill in the configurations (subscription, resource group, region etc.)
4. Click **Review + Create**, then **Create**.

### 3.2 Create the database and collection
1. On the Cosmos DB settings, find **Connection Strings** and copy the primary connection string.
2. Add a new connection on the **MongoDB Compass**, paste the Cosmos DB connection string in the URI section. Then, create a new collection.
    - Database: `bookstore`
    - Collection: `books`

### 3.3 Connection to the application
The connection string is passed to the Python application through the `MONGO_URI` environment variable.

## 4. Python Application
### 4.1 Overview
The application is a RESTful API built using **Flask**, and can perform the CRUD (Create, Read, Update, Delete) operations. The application is connected to the `books` collection in `bookstore` database using the **PyMongo** driver. Books are identified with their `isbn` numbers.

### 4.2 Endpoints
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `bookstore/books`| Displays all of the books in the database. |
| GET | `bookstore/books/<isbn>` | Displays the book with the specified `isbn` number. |
| POST | `bookstore/books` | Adds a new book. |
| PUT | `bookstore/books/<isbn>` | Update the price of the book with the specified `isbn` number. |
| DELETE | `bookstore/books/<isbn>` | Deletes the book with the specified `isbn` number.|

### 4.3 Configuration
The application reads its settings from the environment variables, so the image can run on both CosmosDB and AKS cluster without any changes in the code.

| Variable | Description | Default |
|----------|-------------|---------|
| `MONGO_URI`| MongoDB connection string | none |
| `HOST` | Address Flask listens to | `localhost` |
| `PORT` | Port Flask listens to | `5000` |

### 4.4 Running locally
To run the application, the `MONGO_URI`, `HOST` and `PORT` should be configured as environment variables.
```powershell
pip install -r requirements.txt
$env:MONGO_URI="<connection_string>"
python app/app.py
```
## 5. Docker Image and Azure Container Registry (ACR)
### 5.1 Build the Docker image
The Docker image is built from `python:3.12-slim`. The Dockerfile is as follows:
```Dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt ./
RUN pip install -r requirements.txt
COPY app.py ./
EXPOSE 5000
CMD [ "python", "app.py" ]
```

### 5.2 Sign in, create ACR and push the Docker image
Sign into Microsoft Azure and get the tools:
```powershell
az login

az provider register --namespace Microsoft.ContainerService
az provider register --namespace Microsoft.ContainerRegistry
az provider register --namespace Microsoft.Network
az provider register --namespace Microsoft.Compute
```
Create the resource group:
```powershell
az group create --name <resource_group> --location <region>

az acr create --resource-group <resource_group> --name <acr_name> --sku Basic --admin-enabled true --location <region>
```

To build and push the Docker image:
```powershell
az acr login --name  <acr_name>

docker build -t <acr_name>.azurecr.io/samples/bookstore-api:latest .
docker push <acr_name>.azurecr.io/samples/bookstore-api:latest
```

Verify (the output should be **latest**):
```powershell
az acr repository show-tags --name <acr_name> --repository samples/bookstore-api -o table
```

## 6. Azure Kubernetes Service (AKS)
An AKS cluster with two nodes was created and attached to the ACR so that it can pull the application image:
```powershell
az aks create -g <resource_group> -n <aks_name> --node-count 2 --network-plugin azure --attach-acr <acr_name> --generate-ssh-keys
```

The cluster credentials are then downloaded so that `kubectl` can communicate with the cluster:
```powershell
az aks get-credentials -g <resource_group> -n <aks_name>
kubectl get nodes
```
All nodes should be in the `Ready` state.

## 7. Deploying to Kubernetes
All manifests are stored in the `k8s/` folder and applied to the `bookstoredb` namespace.

| File | Purpose |
|------|---------|
| `namespace.yaml` | Creates the `bookstoredb` namespace. |
| `secret.yaml` | Stores the MongoDB root username and password. |
| `configmap.yaml` | Stores the application settings (`HOST`, `PORT`). |
| `mongodb.yaml` | PersistentVolumeClaim, MongoDB Deployment and the `mongo-service` ClusterIP Service. |
| `deployment.yaml` | Flask application Deployment (2 replicas, image from ACR). |
| `service.yaml` | LoadBalancer Service that exposes the application. |

The manifests are applied in the following order:
```powershell
kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/secret.yaml
kubectl apply -f k8s/configmap.yaml
kubectl apply -f k8s/mongodb.yaml
kubectl apply -f k8s/deployment.yaml
kubectl apply -f k8s/service.yaml
kubectl get pods,svc -n bookstoredb
```
The MongoDB pod and both application pods should be `Running`, and `bookstore-service` should receive an external IP.

**MongoDB.** MongoDB runs as a single-replica Deployment using the `mongo:7` image. The root user is created from the `mongo-secret` Secret, and the data is stored in a 5Gi PersistentVolumeClaim mounted at `/data/db`, so it survives pod restarts.

**Application.** The application runs with 2 replicas for scalability. `HOST` and `PORT` come from the `bookstore-config` ConfigMap, and `MONGO_URI` points to the MongoDB service:
```
mongodb://admin:admin@mongo-service:27017/?authSource=admin
```

**Service discovery.** The application reaches MongoDB through the Kubernetes DNS name `mongo-service`. No pod IPs are hardcoded, so the database pod can be restarted without changing the application configuration.

**Initial data.** The 59 book documents were imported into the AKS MongoDB with MongoDB Compass through a port-forward:
```powershell
kubectl port-forward svc/mongo-service 27018:27017 -n bookstoredb
```
Compass connection string: `mongodb://admin:admin@localhost:27018/?authSource=admin`

## 8. Network Policy
A NetworkPolicy restricts access to the MongoDB pod so that only the application pods can connect to it on port 27017:
```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: mongodb-from-api
  namespace: bookstoredb
spec:
  podSelector:
    matchLabels:
      app: mongodb
  ingress:
    - from:
        - podSelector:
            matchLabels:
              app: bookstore-api
      ports:
        - port: 27017
```
```powershell
kubectl apply -f k8s/networkpolicy.yaml
kubectl get networkpolicy -n bookstoredb
```

## 9. Testing and Verification
Get the external IP of the application:
```powershell
kubectl get svc bookstore-service -n bookstoredb
```
Test the CRUD operations:
```powershell
curl.exe http://<external_ip>/bookstore/books

curl.exe -X POST http://<external_ip>/bookstore/books -H "Content-Type: application/json" -d "{\"isbn\":\"1\",\"title\":\"Test\",\"price\":10}"

curl.exe -X PUT http://<external_ip>/bookstore/books/1 -H "Content-Type: application/json" -d "{\"price\":20}"

curl.exe http://<external_ip>/bookstore/books/1

curl.exe -X DELETE http://<external_ip>/bookstore/books/1
```
The data can also be inspected in MongoDB Compass through the port-forward described in Section 7. The two replicas can be checked with `kubectl get pods -n bookstoredb -o wide`.