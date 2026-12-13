
const databaseName = process.env.MONGO_DATABASE;
const appUsername = process.env.MONGO_APP_USERNAME;
const appPassword = process.env.MONGO_APP_PASSWORD;

if (!databaseName || !appUsername || !appPassword) {
    throw new Error("Missing MongoDB application configuration");
}

const applicationDatabase = db.getSiblingDB(databaseName);

applicationDatabase.createUser({
    user: appUsername,
    pwd: appPassword,
    roles: [
        {
            role: "readWrite",
            db: databaseName
        }
    ]
});

print("MongoDB application user created successfully");
