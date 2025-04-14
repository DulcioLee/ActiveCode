using Microsoft.EntityFrameworkCore;
using APIProject.Models;

namespace APIProject.Models.DBO
{
    public class TodoDb : DbContext
    {
        public TodoDb(DbContextOptions<TodoDb> options) : base(options) { }
        public DbSet<Todo> Todos => Set<Todo>();
    }
}