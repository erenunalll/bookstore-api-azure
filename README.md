# Bookstore API with Flask on Azure Kubernetes Services (AKS)
## Objective
The aim of this project is to develop an API using Flask that can perform CRUD (Create, Read, Update, Delete) operations.

## Technologies
- PyMongo
- MongoDB
- Flask
- Azure Kubernetes Service
- Azure Container Registry
- Azure Cosmos DB
- Docker

## Data
Dataset used in this project is in `bookstore` folder and each document has structure:
```json
{
    "isbn": string,
    "title": string,
    "year": int,
    "price": float,
    "page": int,
    "category": string,
    "coverPhoto": string,
    "publisher": {
      "id": int,
      "name": string
    },
    "author": {
      "identityNo": string,
      "firstName": string,
      "lastName": string
    }
}
```
