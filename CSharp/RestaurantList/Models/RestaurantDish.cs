using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;

namespace RestaurantList.Models
{
    public class RestaurantDish
    {
        public int RestaurantId { get; set; }
        public required Restaurant Restaurant { get; set; } 
        public int DishId { get; set; }
        public required Dish Dish { get; set; }
    }
}